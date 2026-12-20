"""Run the fixed-search baseline: python -m agent.baseline --help."""
import argparse
import hashlib
import json
import time
import subprocess
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from agent.api_usage import (COST_NOTE, DEFAULT_LIMITS, DEFAULT_MODEL, REASONING, FINAL_CALL_MAX_OUTPUT_TOKENS,
                             FINAL_EVIDENCE_CAP, APIUsageTracker,
                             BudgetExceededError, IncompleteResponseError, UsageLimits, call_llm,
                             request_bytes, require_complete, summarise_ledger)
from agent.baseline_report import SYNTHESIS_INSTRUCTIONS, save_outputs, synthesis_response_format
from agent.sufficiency import SUFFICIENCY_FORMAT_VERSION
from agent.fixed_search import prepare_queries, select_publications
from agent.openalex_retrieval import ALLOWED_WORK_TYPES, LANGUAGE, MAX_ABSTRACT_WORDS, retrieve_publications
from agent.report_finalise import run_time_text, verification_time_text
from agent.verifier import evidence_snapshot
from agent.progress import Progress, silent

ADAPTIVE_BASE_COMMIT = "32fb556e30d59e2a6e995e23b5c464494af7658d"
RETRIEVAL_POLICY = {"work_types": ALLOWED_WORK_TYPES, "has_abstract": True, "language": LANGUAGE,
                    "max_abstract_words": MAX_ABSTRACT_WORDS,
                    "selection": "first eligible in query order, then provider rank"}


def implementation_version():
    """Fingerprint executable sources, including uncommitted work; never read env."""
    root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    for path in sorted((root / "agent").glob("*.py")) + [root / "requirements.txt"]:
        digest.update(str(path.relative_to(root)).encode() + b"\0" + path.read_bytes())
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return {"git_head": revision.stdout.strip() if revision.returncode == 0 else None,
            "source_sha256": digest.hexdigest(), "scope": "agent/*.py and requirements.txt"}


class BaselineConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    model: str = DEFAULT_MODEL
    max_queries: int = Field(default=4, ge=1, le=20)
    max_results_per_query: int = Field(default=20, ge=1, le=100)
    # The same cap as the adaptive agent's assessment input (ADR-003).
    max_selected: int = Field(default=FINAL_EVIDENCE_CAP, ge=1, le=FINAL_EVIDENCE_CAP)
    # Same call and token defaults as the adaptive agent (R-009); the baseline
    # has no iterations.
    max_api_calls: int = Field(default=DEFAULT_LIMITS.max_api_calls, ge=2)
    max_tokens: int = Field(default=DEFAULT_LIMITS.max_tokens, ge=1)
    max_output_tokens: int = Field(default=FINAL_CALL_MAX_OUTPUT_TOKENS, ge=1)
    min_citations: int = Field(default=0, ge=0)
    year_from: int | None = Field(default=None, ge=1, le=9999)
    year_to: int | None = Field(default=None, ge=1, le=9999)

    @model_validator(mode="after")
    def validate_settings(self):
        if self.year_from is not None and self.year_to is not None and self.year_from > self.year_to:
            raise ValueError("year_from cannot exceed year_to")
        if not self.model.strip():
            raise ValueError("model cannot be empty")
        return self


def derive_totals(execution):
    """Baseline counters derived from the shared usage ledger (R-012)."""
    ledger = execution.get("usage_ledger", [])
    synthesis = [r for r in ledger if r["component"] == "baseline_synthesis"]
    execution.update(
        retrieval_calls=sum(r["component"] == "openalex" for r in ledger),
        synthesis_calls=len(synthesis),
        input_tokens=sum(r.get("input_tokens") or 0 for r in synthesis),
        output_tokens=sum(r.get("output_tokens") or 0 for r in synthesis),
        usage_complete=all(r.get("input_tokens") is not None and r.get("output_tokens") is not None
                           and not r.get("usage_estimated") for r in synthesis))


def estimate_cost(execution):
    """List-price estimate from the shared price table; unknown is never reported as zero."""
    summary = execution.get("usage_summary") or summarise_ledger(execution.get("usage_ledger", []))
    llm_records = [r for r in execution.get("usage_ledger", []) if r.get("model")]
    total = summary["run_total"]
    llm = 0.0 if not llm_records else (total["estimated_cost_usd"] if total["cost_complete"] else None)
    return {"currency": "USD", "kind": "estimate_from_list_prices", "llm": llm,
            "retrieval": None, "total": llm, "prices": summary["prices"], "note": COST_NOTE}


def synthesize_state(state, destination, config, client_factory=None):
    """The exact same final LLM request for either retrieval workflow."""
    client_factory = client_factory or OpenAI
    execution = state["execution"]
    if not state["selected_publications"]:
        execution["status"] = "no_evidence"
        return
    response_format = synthesis_response_format(state["selected_publications"])
    context = {"research_question": state["research_question"],
               "publications": [{k: p.get(k) for k in ("publication_id", "title", "authors", "publication_year", "doi", "url", "abstract")}
                                for p in state["selected_publications"]]}
    request_input = [{"role": "system", "content": SYNTHESIS_INSTRUCTIONS},
                     {"role": "user", "content": json.dumps(context, ensure_ascii=False)}]
    if execution["api_calls"] >= config.max_api_calls:
        execution["status"] = "request_limit_reached"
        return
    tracker = APIUsageTracker(execution, UsageLimits(max_api_calls=config.max_api_calls,
                                                    max_tokens=config.max_tokens))
    output_limit = config.max_output_tokens
    # Same estimator as the adaptive assessment. The baseline makes no LLM call
    # before synthesis, so this is always the raw byte bound (ADR-002).
    estimate = tracker.estimate("baseline_synthesis", request_bytes(request_input, response_format),
                                output_limit)
    execution["estimated_synthesis_tokens"] = estimate
    remaining = config.max_tokens - execution["tokens_used"]
    if estimate > remaining:
        # Skip rather than shrink the output limit: a synthesis cut short to fit
        # is not comparable with the adaptive workflow's (ADR-002).
        execution["status"] = "token_preflight_limit_reached"
        execution["status_reason"] = (
            f"synthesis needs up to {estimate} tokens including the full {output_limit}-token "
            f"output allowance; {remaining} remain within --max-tokens")
        return
    # Citation integrity compares the saved records with these (ADR-004).
    state["synthesis_evidence"] = evidence_snapshot(state["selected_publications"])
    (destination / "synthesis_request.json").write_text(json.dumps({
        "model": config.model, "input": request_input, "max_output_tokens": output_limit,
        "temperature": 0, "reasoning": REASONING, "schema": response_format.model_json_schema(),
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        with client_factory(max_retries=0, timeout=60) as client:
            # The ledger records the attempt even if it fails, so failures still count.
            response = call_llm(tracker, "baseline_synthesis", client.responses.parse,
                                model=config.model, input=request_input, text_format=response_format,
                                estimated_tokens=estimate,
                                temperature=0, reasoning=REASONING, max_output_tokens=output_limit)
    except ValidationError as error:
        # The SDK raises while parsing truncated or malformed output.
        raise IncompleteResponseError(
            f"response could not be parsed ({error.error_count()} validation error(s))") from error
    finally:
        derive_totals(execution)
    state["synthesis"] = require_complete(response).model_dump()
    if execution["tokens_used"] > config.max_tokens:
        execution["status"] = "token_limit_exceeded"
    elif execution["status"] == "running":
        execution["status"] = "completed"


def _selection_line(state, config):
    reasons = {}
    for item in state["excluded"]:
        reasons[item["reason"]] = reasons.get(item["reason"], 0) + 1
    excluded = ", ".join(f"{reason} {count}" for reason, count in sorted(reasons.items())) or "none"
    return (f"Selection: {len(state['selected_publications'])} of {len(state['publications'])} retrieved "
            f"(limit {config.max_selected}, in OpenAlex order); excluded: {excluded}")


def _verification_line(verification):
    bib = verification.get("metrics", {}).get("bibliography", {})
    return (f"Verification: {verification.get('verification_status')}; integrity "
            f"{'passed' if verification.get('integrity_passed') else 'not passed'}; "
            f"references verified {bib.get('verified', 0)} of {bib.get('references', 0)}")


def run_baseline(question, output_dir, *, queries=None, config=None, progress=None):
    config = config or BaselineConfig()
    # One line per step (agent/progress.py); it only reports, never decides.
    log = progress or silent
    fixed_queries = prepare_queries(question, queries, config.max_queries)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=False)  # Never overwrite another run.
    started = time.perf_counter()
    execution = {"status": "running", "api_calls": 0, "tokens_used": 0,
                 "retrieval_calls": 0, "synthesis_calls": 0, "input_tokens": 0,
                 "output_tokens": 0, "usage_complete": True}
    state = {"schema_version": 2, "system": "fixed_search_baseline",
             # Marks the three-level evidence_sufficiency; older states hold a boolean (ADR-006).
             "synthesis_format_version": SUFFICIENCY_FORMAT_VERSION,
             "implementation_version": implementation_version(),
             "research_question": question.strip(), "queries": fixed_queries,
             "configuration": config.model_dump(), "adaptive_base_commit": ADAPTIVE_BASE_COMMIT,
             "retrieval_policy": RETRIEVAL_POLICY,
             "prompt_sha256": hashlib.sha256(SYNTHESIS_INSTRUCTIONS.encode()).hexdigest(),
             "search_history": [], "publications": [], "selected_publications": [],
             "excluded": [], "synthesis": None, "execution": execution}
    # Retrieval gets at most N-1 attempts, reserving one request for synthesis.
    tracker = APIUsageTracker(execution, UsageLimits(max_api_calls=config.max_api_calls - 1,
                                                    max_tokens=config.max_tokens))
    batches = []
    stage = "retrieval"
    try:
        for query in fixed_queries:
            if tracker.remaining_api_calls() == 0:
                execution["status"] = "retrieval_limit_reached"
                break
            record = {"query": query, "status": "started", "results_count": 0}
            state["search_history"].append(record)
            attempts_before = execution["api_calls"]
            try:
                publications = retrieve_publications(
                    query, max_results=config.max_results_per_query,
                    min_citations=config.min_citations, year_from=config.year_from, year_to=config.year_to,
                    tracker=tracker, retain_missing_abstracts=True)
                batches.append((query, publications))
                record.update(status="completed", results_count=len(publications))
                log(f"Search: \"{query}\": {len(publications)} results")
            except BudgetExceededError:
                record["status"] = "request_limit_reached"
                execution["status"] = "retrieval_limit_reached"
                break
            except Exception:
                record["status"] = "failed"
                raise
            finally:
                record["attempts"] = execution["api_calls"] - attempts_before
                derive_totals(execution)
                state["publications"], state["selected_publications"], state["excluded"] = select_publications(batches, config.max_selected)
                save_outputs(state, destination)

        log(_selection_line(state, config))
        if not state["selected_publications"]:
            if execution["status"] == "running":
                execution["status"] = "no_evidence"
            return state

        stage = "synthesis"
        synthesize_state(state, destination, config, client_factory=OpenAI)
        log(f"Synthesis: {execution['status']}")
    except Exception as exc:
        log(f"Failed at {stage} ({type(exc).__name__})")
        execution["status"] = "failed"
        state["failure"] = {"stage": stage, "type": type(exc).__name__}
        if isinstance(exc, IncompleteResponseError):
            state["failure"]["reason"] = exc.reason
    except KeyboardInterrupt:
        execution["status"] = "interrupted"
        raise
    finally:
        execution["runtime_seconds"] = round(time.perf_counter() - started, 6)
        derive_totals(execution)
        execution["estimated_cost"] = estimate_cost(execution)
        save_outputs(state, destination, final=True)
        outcome = state.get("evidence_outcome") or {}
        if outcome.get("evidence_sufficiency"):
            log(f"Sufficiency: {outcome['evidence_sufficiency']} ({outcome.get('evidence_sufficiency_source')})")
        log(_verification_line(state["verification"]))
        if state.get("report_files", {}).get("report_html"):
            log(f"Report: {state['report_files']['report_html']}")
        if progress is not None:
            progress.write(destination)
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True)
    parser.add_argument("--query", action="append", help="Repeat for an ordered, predefined query set; default: question")
    parser.add_argument("--output-dir", required=True, help="New directory for this run")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--quiet", action="store_true",
                        help="Do not print the progress lines; run_log.txt is still written.")
    for name in ("max_queries", "max_results_per_query", "max_selected", "max_api_calls", "max_tokens", "max_output_tokens", "min_citations", "year_from", "year_to"):
        parser.add_argument("--" + name.replace("_", "-"), type=int, default=BaselineConfig.model_fields[name].default)
    args = vars(parser.parse_args(argv))
    question, queries, destination = args.pop("question"), args.pop("query"), args.pop("output_dir")
    quiet = args.pop("quiet")
    try:
        config = BaselineConfig(**args)
        state = run_baseline(question, destination, queries=queries, config=config,
                             progress=Progress(quiet=quiet))
    except (ValueError, FileExistsError) as exc:
        parser.error(str(exc))
    status = state["execution"]["status"]
    print(f"Baseline status: {status}. Outputs: {destination}. Human review required.")
    if state.get("failure"):
        print(f"Failure: {state['failure']['stage']} / {state['failure']['type']}"
              + (f" ({state['failure']['reason']})" if state["failure"].get("reason") else ""))
    if state.get("report_files", {}).get("report_html_uri"):
        print(f"Report: {state['report_files']['report_html_uri']}")
    verification = state["verification"]
    print(f"Run time: {run_time_text(state['execution'])}")
    print("Verification time: " + verification_time_text(state["execution"], verification.get("elapsed_seconds")))
    print(_verification_line(verification))
    # The exit code depends on integrity only (ADR-004).
    if not verification["mechanical_checks_passed"]:
        return 1
    return 0 if status in ("completed", "no_evidence") else 1


if __name__ == "__main__":
    raise SystemExit(main())
