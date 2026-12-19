"""The offline LLM judge of ADR-003. Live calls incur API usage.

python -m evaluation.experiment.report_judge sample --items OUT/review_items.json --output judge_sample.json
python -m evaluation.experiment.report_judge all --experiment DIR --output judge_all.json
Add --estimate to count the calls and tokens without making any.

It scores the same fields as the human review, plus the relevance of each
cited publication, with a prompt generated from rubric.md. It runs after the
experiment, never inside a run, and never reads human labels or the review
key: it takes only review_items.json or the saved runs.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model

from agent.api_usage import (MODEL_PRICES, APIUsageTracker, IncompleteResponseError, UsageLimits, call_llm,
                             estimate_tokens, request_bytes, require_complete, summarise_ledger)
from agent.sufficiency import PLAIN_WORDS
from evaluation.experiment import runs as saved_runs
from evaluation.experiment.rubric import render, rubric_sha256, sha256_text

COMPONENT = "report_judge"
# A different model from the agents' (ADR-003). Temperature 0 and the
# structured schema, as in the agents; reasoning effort "none" for the same
# reason as ADR-005: the API rejects temperature 0 at the default effort.
JUDGE_MODEL = "gpt-6-sol"
SETTINGS = {"temperature": 0, "reasoning": {"effort": "none"}, "max_output_tokens": 1500}

INTRO = """You are an independent reviewer of statements in preliminary literature reports.
Apply the rubric below exactly. Judge only from the abstracts you are given, not from your
own knowledge of the topic. Return only the structured result."""
STATEMENT_TASK = """TASK: judge the statement's claim support against its cited abstracts together,
give a justification (required when the level is not Full), and judge the relevance of
each cited publication on its own abstract."""
SUFFICIENCY_TASK = """TASK: say whether you Agree or Disagree with the report's evidence-sufficiency
level, judged against the definitions and all the evidence supplied; when you disagree,
name the aspect concerned in the justification."""


def system_prompt(task):
    return f"{INTRO}\n\n{render('judge')}\n{task}\n"


PROMPTS = {"statement": system_prompt(STATEMENT_TASK), "sufficiency": system_prompt(SUFFICIENCY_TASK)}
PROMPT_SHA256 = sha256_text(PROMPTS["statement"] + "\0" + PROMPTS["sufficiency"])


class SufficiencyJudgement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agree: Literal["Agree", "Disagree"]
    justification: str


def statement_schema(citation_ids):
    ids = tuple(citation_ids)
    relevance = create_model("CitationRelevance", __config__=ConfigDict(extra="forbid"),
                             publication_id=(Literal[ids], ...),
                             relevance=(Literal["Relevant", "Irrelevant"], ...))
    return create_model("StatementJudgement", __config__=ConfigDict(extra="forbid"),
                        support=(Literal["Full", "Partial", "None"], ...), justification=(str, ...),
                        citation_relevance=(list[relevance], Field(min_length=len(ids), max_length=len(ids))))


def statement_request(item):
    content = {"research_question": item["research_question"], "statement_type": item["statement_type"],
               "statement": item["statement"],
               "cited_publications": [{k: c.get(k) for k in ("publication_id", "title", "year", "abstract")}
                                      for c in item["citations"]]}
    messages = [{"role": "system", "content": PROMPTS["statement"]},
                {"role": "user", "content": json.dumps(content, ensure_ascii=False)}]
    return messages, statement_schema([c["publication_id"] for c in item["citations"]])


def sufficiency_request(item):
    level = item["level"]
    content = {"research_question": item["research_question"],
               "level": f"{level}: {PLAIN_WORDS.get(level, '')}",
               "assessment_paragraph": item["assessment_paragraph"],
               "evidence_supplied": [{k: e.get(k) for k in ("publication_id", "title", "year", "abstract")}
                                     for e in item["evidence"]]}
    messages = [{"role": "system", "content": PROMPTS["sufficiency"]},
                {"role": "user", "content": json.dumps(content, ensure_ascii=False)}]
    return messages, SufficiencyJudgement


def items_from_file(path):
    """Blinded items from make_review_sheet. Labels and the key are refused."""
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xls", ".csv") or "key" in path.stem:
        raise ValueError("The judge reads only review_items.json: never the completed sheet or the key.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if any(field in s for s in data["statements"] for field in ("support", "system")):
        raise ValueError("The items file holds labels or system names; the judge must not read them.")
    return ([{"item_id": s["item_id"], "kind": "statement", **s} for s in data["statements"]]
            + [{"item_id": d["item_id"], "kind": "sufficiency", **d} for d in data["sufficiency"]])


def items_from_experiment(units):
    """Every statement of every completed run, and every model-set sufficiency decision.

    The unit is recorded for the analysis; it is never part of the prompt.
    """
    items = []
    for unit in units:
        if not unit.get("report_written"):
            continue
        for statement in unit["statements"]:
            items.append({"item_id": f"{unit['unit']}/{statement['kind']}/{statement['index']}", "kind": "statement",
                          "unit": unit["unit"], "research_question": unit["question"],
                          "statement_type": saved_runs.KIND_LABELS[statement["kind"]],
                          "statement_kind": statement["kind"], "statement": statement["text"],
                          "citations": [{"publication_id": pid, **unit["evidence"].get(pid, {})}
                                        for pid in statement["citation_ids"]]})
        sufficiency = unit.get("sufficiency") or {}
        if sufficiency.get("source") == "model" and sufficiency.get("level"):
            assessment = sufficiency.get("assessment") or {}
            items.append({"item_id": f"{unit['unit']}/sufficiency", "kind": "sufficiency", "unit": unit["unit"],
                          "research_question": unit["question"], "level": sufficiency["level"],
                          "assessment_paragraph": assessment.get("text", ""),
                          "evidence": [{"publication_id": pid, **record} for pid, record in unit["evidence"].items()]})
    return items


def request_for(item):
    return statement_request(item) if item["kind"] == "statement" else sufficiency_request(item)


def estimate(items):
    sizes = [request_bytes(*request_for(item)) for item in items]
    upper = sum(estimate_tokens(size, SETTINGS["max_output_tokens"]) for size in sizes)
    prices = MODEL_PRICES.get(JUDGE_MODEL)
    return {"calls": len(items), "request_bytes": sum(sizes), "upper_bound_tokens": upper,
            "input_upper_bound_tokens": upper - len(items) * SETTINGS["max_output_tokens"],
            "price_known": prices is not None,
            "upper_bound_cost_usd": None if prices is None else round(
                ((upper - len(items) * SETTINGS["max_output_tokens"]) * prices["input_usd_per_million"]
                 + len(items) * SETTINGS["max_output_tokens"] * prices["output_usd_per_million"]) / 1_000_000, 6)}


def make_client():
    from openai import OpenAI
    return OpenAI(max_retries=0, timeout=120)


def judge(items, *, client=None, max_calls=500):
    """One call per item; a failed or invalid response is recorded, not retried."""
    client = client or make_client()
    execution = {"api_calls": 0, "tokens_used": 0}
    tracker = APIUsageTracker(execution, UsageLimits(max_api_calls=max_calls, max_tokens=10_000_000))
    stamp = {"model": JUDGE_MODEL, "settings": SETTINGS, "prompt_sha256": PROMPT_SHA256,
             "rubric_sha256": rubric_sha256()}
    results = []
    for item in items:
        messages, schema = request_for(item)
        base = {"item_id": item["item_id"], "kind": item["kind"], **({"unit": item["unit"]} if "unit" in item else {}),
                **stamp}
        try:
            response = call_llm(tracker, COMPONENT, client.responses.parse, model=JUDGE_MODEL, input=messages,
                                text_format=schema, temperature=SETTINGS["temperature"],
                                reasoning=SETTINGS["reasoning"], max_output_tokens=SETTINGS["max_output_tokens"])
            parsed = require_complete(response).model_dump()
        except (IncompleteResponseError, ValidationError) as error:
            results.append({**base, "status": "invalid_output", "error": type(error).__name__})
            continue
        except Exception as error:
            results.append({**base, "status": "failed", "error": type(error).__name__})
            continue
        if item["kind"] == "statement":
            relevance = {r["publication_id"]: r["relevance"] for r in parsed["citation_relevance"]}
            if set(relevance) != {c["publication_id"] for c in item["citations"]}:
                results.append({**base, "status": "invalid_output", "error": "citation_relevance_mismatch"})
                continue
            parsed["citation_relevance"] = relevance
        results.append({**base, "status": "ok", **parsed})
    return results, execution.get("usage_ledger", [])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("sample", "all"))
    parser.add_argument("--items", type=Path, help="sample: review_items.json from make_review_sheet.")
    parser.add_argument("--experiment", type=Path, help="all: an experiment directory.")
    parser.add_argument("--comparison", type=Path, action="append", help="all, dry run: run_comparison directories.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit", type=int, help="Judge only the first N items (smoke calls).")
    parser.add_argument("--estimate", action="store_true", help="Count calls and tokens; make no call.")
    args = parser.parse_args(argv)
    try:
        if args.mode == "sample":
            if not args.items:
                parser.error("sample mode needs --items")
            items, source = items_from_file(args.items), args.items.name
        else:
            if args.experiment:
                _, units = saved_runs.load_experiment(args.experiment)
                source = args.experiment.name
            elif args.comparison:
                units, source = saved_runs.load_comparisons(args.comparison), [p.name for p in args.comparison]
            else:
                parser.error("all mode needs --experiment or --comparison")
            items = items_from_experiment(units)
    except ValueError as error:
        parser.error(str(error))
    if args.limit is not None:
        items = items[:args.limit]
    if args.estimate:
        print(json.dumps({"model": JUDGE_MODEL, **estimate(items)}, indent=2))
        return 0
    if args.output.exists():
        parser.error("The output file exists; choose a new one.")
    results, ledger = judge(items)
    output = {"format": 1, "created_at": datetime.now(timezone.utc).isoformat(), "mode": args.mode,
              "source": source, "model": JUDGE_MODEL, "settings": SETTINGS, "prompt_sha256": PROMPT_SHA256,
              "rubric_sha256": rubric_sha256(), "results": results,
              "usage_summary": summarise_ledger(ledger), "usage_ledger": ledger}
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    ok = sum(r["status"] == "ok" for r in results)
    print(f"Judge results: {args.output} ({ok} of {len(results)} ok)")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
