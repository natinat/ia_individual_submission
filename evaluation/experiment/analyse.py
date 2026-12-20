"""Compute every measure and the decision rule of ADR-003. No API calls.

python -m evaluation.experiment.analyse --experiment DIR --sheet completed_sheet.xlsx \
    --key review_key.json --judge-sample judge_sample.json --judge-all judge_all.json --output-dir OUT

Writes results.json and summary.md. Written and tested on synthetic data with
known answers before any experiment data existed.
"""
import argparse
import hashlib
import json
import math
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import combinations
from pathlib import Path
from statistics import NormalDist

from openpyxl import load_workbook

from evaluation.experiment import runs as saved_runs

SYSTEMS = ("adaptive", "baseline")
Z = NormalDist().inv_cdf(0.975)
MARGIN_PP = 5
QUESTIONS_REQUIRED = 3
SUPPORT = ("Full", "Partial", "None")
AGREE = ("Agree", "Disagree")
RELEVANCE = ("Relevant", "Irrelevant")
DERIVED_RELEVANCE = {"Full": "Relevant", "None": "Irrelevant"}


# --- Statistics ---------------------------------------------------------------

def wilson(k, n, z=Z):
    """The Wilson score interval for k of n (Wilson, 1927)."""
    if n == 0:
        return None
    p = k / n
    denominator = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denominator
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denominator
    return [max(0.0, centre - half), min(1.0, centre + half)]


def newcombe(k1, n1, k2, n2, z=Z):
    """The interval for p1 - p2 by Newcombe's hybrid score method (Newcombe, 1998)."""
    if not n1 or not n2:
        return None
    p1, p2 = k1 / n1, k2 / n2
    (l1, u1), (l2, u2) = wilson(k1, n1, z), wilson(k2, n2, z)
    d = p1 - p2
    return [d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)]


def cohen_kappa(pairs, labels):
    """Cohen's (1960) kappa for (rater 1, rater 2) pairs; None when chance agreement is 1."""
    n = len(pairs)
    if not n:
        return None
    observed = sum(a == b for a, b in pairs) / n
    first, second = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(first[label] * second[label] for label in labels) / (n * n)
    return None if chance == 1 else (observed - chance) / (1 - chance)


def confusion(pairs, labels):
    return {a: {b: sum(1 for x, y in pairs if x == a and y == b) for b in labels} for a in labels}


def agreement(pairs, labels):
    n = len(pairs)
    return {"n": n, "agreement": sum(a == b for a, b in pairs) / n if n else None,
            "cohen_kappa": cohen_kappa(pairs, labels), "confusion_matrix_rows_human": confusion(pairs, labels)}


def precision_recall(pairs, labels):
    """Per class, with the human-derived label as the reference."""
    out = {}
    for label in labels:
        predicted = sum(1 for _, judge in pairs if judge == label)
        actual = sum(1 for human, _ in pairs if human == label)
        hits = sum(1 for human, judge in pairs if human == judge == label)
        out[label] = {"precision": hits / predicted if predicted else None,
                      "recall": hits / actual if actual else None, "support": actual}
    return out


def proportion(k, n):
    return {"full": k, "reviewed": n, "recall": k / n if n else None, "wilson_95": wilson(k, n)}


# --- Inputs -------------------------------------------------------------------

def _column(sheet, name):
    header = [cell.value for cell in sheet[1]]
    if name not in header:
        raise ValueError(f"The sheet {sheet.title!r} has no column {name!r}.")
    return header.index(name)


def read_sheet(path):
    """The human labels: {'statements': {id: {...}}, 'sufficiency': {id: {...}}, 'problems': [...]}."""
    book = load_workbook(path, read_only=True)
    labels, problems = {"statements": {}, "sufficiency": {}}, []
    for tab, field, allowed, key in (("Statements", "support", SUPPORT, "statements"),
                                     ("Sufficiency", "agree", AGREE, "sufficiency")):
        sheet = book[tab]
        id_col, value_col, why_col = (_column(sheet, n) for n in ("item_id", field, "justification"))
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or row[id_col] is None:
                continue
            value = (str(row[value_col]).strip() if row[value_col] is not None else "")
            why = (str(row[why_col]).strip() if row[why_col] is not None else "")
            if not value:
                problems.append({"item_id": row[id_col], "problem": "not_scored"})
                continue
            if value not in allowed:
                problems.append({"item_id": row[id_col], "problem": "invalid_value", "value": value})
                continue
            if value in ("Partial", "None", "Disagree") and not why:
                problems.append({"item_id": row[id_col], "problem": "justification_missing"})
            labels[key][row[id_col]] = {field: value, "justification": why}
    labels["problems"] = problems
    return labels


def _results(judge):
    return {r["item_id"]: r for r in (judge or {}).get("results", []) if r.get("status") == "ok"}


# --- Measures -----------------------------------------------------------------

def primary(key, human):
    per_system, per_question = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for item_id, ref in key["statements"].items():
        label = human["statements"].get(item_id)
        if label is None:
            continue
        full = label["support"] == "Full"
        for bucket in (per_system[ref["system"]], per_question[(ref["question_id"], ref["system"])]):
            bucket[0] += full
            bucket[1] += 1
    systems = {s: proportion(*per_system[s]) for s in SYSTEMS}
    (ka, na), (kb, nb) = per_system["adaptive"], per_system["baseline"]
    difference = (Fraction(ka, na) - Fraction(kb, nb)) * 100 if na and nb else None
    interval = newcombe(ka, na, kb, nb)
    questions = sorted({q for q, _ in per_question} | {r["question_id"] for r in key["statements"].values()})
    by_question = {}
    for q in questions:
        a, b = proportion(*per_question[(q, "adaptive")]), proportion(*per_question[(q, "baseline")])
        # A tie, or a question where either system has nothing reviewed, is not higher.
        higher = a["recall"] is not None and b["recall"] is not None and a["recall"] > b["recall"]
        by_question[q] = {"adaptive": a, "baseline": b, "adaptive_higher": higher}
    return {"systems": systems,
            "difference_pp": None if difference is None else float(difference),
            "difference_exact": None if difference is None else f"{difference.numerator}/{difference.denominator}",
            "newcombe_95_pp": None if interval is None else [100 * interval[0], 100 * interval[1]],
            "per_question": by_question}, difference, interval


def precision(units, judge_all):
    if judge_all is None:
        return None
    system_of = {u["unit"]: u["system"] for u in units}
    counts = {s: Counter() for s in SYSTEMS}
    for result in _results(judge_all).values():
        if result["kind"] != "statement" or result.get("unit") not in system_of:
            continue
        counts[system_of[result["unit"]]].update(result["citation_relevance"].values())
    failed = sum(r.get("status") != "ok" for r in judge_all.get("results", []))
    out = {}
    for system, c in counts.items():
        total = c["Relevant"] + c["Irrelevant"]
        out[system] = {"relevant": c["Relevant"], "judged_citations": total,
                       "precision": c["Relevant"] / total if total else None}
    out["judge_items_not_ok"] = failed
    return out


def integrity(units):
    completed = [u for u in units if u.get("report_written")]
    failures = [u["unit"] for u in completed if u.get("integrity_passed") is not True]
    return {"completed_runs": {s: sum(u["system"] == s for u in completed) for s in SYSTEMS},
            "runs_without_report": [u["unit"] for u in units if not u.get("report_written")],
            "integrity_failures": failures}


def decision(primary_result, difference, interval, precision_result, integrity_result):
    conditions = {
        "recall_margin": {"required_pp": MARGIN_PP, "difference_pp": primary_result["difference_pp"],
                          "met": None if difference is None else difference >= MARGIN_PP},
        "precision_not_lower": {
            "adaptive": None if precision_result is None else precision_result["adaptive"]["precision"],
            "baseline": None if precision_result is None else precision_result["baseline"]["precision"],
            "met": None},
        "no_integrity_failures": {"failures": integrity_result["integrity_failures"],
                                  "met": not integrity_result["integrity_failures"]},
        "per_question": {"required": QUESTIONS_REQUIRED,
                         "adaptive_higher_on": sum(q["adaptive_higher"]
                                                   for q in primary_result["per_question"].values()),
                         "met": None},
    }
    pa, pb = conditions["precision_not_lower"]["adaptive"], conditions["precision_not_lower"]["baseline"]
    if pa is not None and pb is not None:
        conditions["precision_not_lower"]["met"] = pa >= pb
    conditions["per_question"]["met"] = conditions["per_question"]["adaptive_higher_on"] >= QUESTIONS_REQUIRED
    undetermined = [name for name, c in conditions.items() if c["met"] is None]
    indicative = not undetermined and all(c["met"] for c in conditions.values())
    confirmed = indicative and interval is not None and interval[0] > 0
    outcome = ("not determined" if undetermined else "confirmed benefit" if confirmed
               else "indicative benefit" if indicative else "no demonstrated benefit")
    return {"conditions": conditions, "indicative": indicative, "confirmed": confirmed,
            "confirmed_requires": "the indicative conditions and a Newcombe 95% interval above zero",
            "outcome": outcome, "not_determined_because": undetermined}


def _cost(summary):
    run = (summary or {}).get("run_total") or {}
    return run.get("estimated_cost_usd"), run.get("cost_complete", False)


def secondary(units, key, human, judge_all):
    completed = [u for u in units if u.get("report_written")]
    out = {}
    out["human_support_distribution"] = {s: {label: 0 for label in SUPPORT} for s in SYSTEMS}
    for item_id, ref in key["statements"].items():
        if item_id in human["statements"]:
            out["human_support_distribution"][ref["system"]][human["statements"][item_id]["support"]] += 1
    levels = {s: Counter() for s in SYSTEMS}
    for u in completed:
        level = (u.get("sufficiency") or {}).get("level")
        levels[u["system"]][f"{level} ({(u.get('sufficiency') or {}).get('source')})"] += 1
    out["sufficiency_levels"] = {s: dict(sorted(c.items())) for s, c in levels.items()}
    agree = {s: [0, 0] for s in SYSTEMS}
    for item_id, ref in key["sufficiency"].items():
        if item_id in human["sufficiency"]:
            agree[ref["system"]][0] += human["sufficiency"][item_id]["agree"] == "Agree"
            agree[ref["system"]][1] += 1
    out["human_sufficiency_agree"] = {s: {"agree": a, "reviewed": n, "rate": a / n if n else None}
                                      for s, (a, n) in agree.items()}
    full_by_system = None
    if judge_all is not None:
        system_of = {u["unit"]: u["system"] for u in units}
        judged = {s: Counter() for s in SYSTEMS}
        for result in _results(judge_all).values():
            if result["kind"] == "statement" and result.get("unit") in system_of:
                judged[system_of[result["unit"]]][result["support"]] += 1
        out["judge_support_all_statements"] = {
            s: {**{label: c[label] for label in SUPPORT}, "share_full": c["Full"] / sum(c.values()) if c else None}
            for s, c in judged.items()}
        full_by_system = {s: judged[s]["Full"] for s in SYSTEMS}
    verifier = {}
    for s in SYSTEMS:
        mine = [u for u in completed if u["system"] == s]
        bib = Counter()
        notes = Counter()
        for u in mine:
            bib.update({k: v for k, v in (u.get("bibliography") or {}).items() if isinstance(v, int)})
            notes.update(u.get("notes_by_reason") or {})
        verifier[s] = {"runs": len(mine), "integrity_passed": sum(u.get("integrity_passed") is True for u in mine),
                       "references": dict(bib), "notes_by_reason": dict(notes)}
    out["verifier"] = verifier
    cited_share, coverage, effort = defaultdict(list), [], defaultdict(list)
    for u in completed:
        evidence = set(u.get("evidence") or {})
        cited = {pid for s in u["statements"] for pid in s["citation_ids"]} & evidence
        if evidence:
            cited_share[u["system"]].append(len(cited) / len(evidence))
        if u["system"] == "adaptive" and u.get("coverage") and u["coverage"]["subquestions"]:
            coverage.append({"unit": u["unit"], "meeting_target": u["coverage"]["meeting"],
                             "subquestions": u["coverage"]["subquestions"]})
        summary = u.get("usage_summary") or {}
        cost, complete = _cost(summary)
        effort[u["system"]].append({
            "unit": u["unit"], "retrieved_publications": u.get("retrieved_publications"),
            "evidence_passed": len(evidence),
            "calls": (summary.get("budgeted_total") or {}).get("calls"),
            "tokens": (summary.get("budgeted_total") or {}).get("total_tokens"),
            "runtime_seconds": u.get("runtime_seconds"), "cost_usd": cost, "cost_complete": complete})
    out["share_of_selected_cited"] = {s: {"mean": sum(v) / len(v) if v else None, "runs": len(v)}
                                      for s, v in ((s, cited_share[s]) for s in SYSTEMS)}
    out["adaptive_coverage"] = coverage
    out["search_effort_per_run"] = {s: effort[s] for s in SYSTEMS}
    components = {s: defaultdict(lambda: {"calls": 0, "total_tokens": 0, "latency_seconds": 0.0,
                                          "estimated_cost_usd": 0.0}) for s in SYSTEMS}
    for u in completed:
        for name, item in ((u.get("usage_summary") or {}).get("components") or {}).items():
            c = components[u["system"]][name]
            c["calls"] += item.get("calls") or 0
            c["total_tokens"] += item.get("total_tokens") or 0
            c["latency_seconds"] += item.get("latency_seconds") or 0.0
            c["estimated_cost_usd"] += item.get("estimated_cost_usd") or 0.0
    out["cost_and_time_by_component"] = {s: dict(c) for s, c in components.items()}
    totals = {}
    for s in SYSTEMS:
        costs = [e["cost_usd"] for e in effort[s]]
        totals[s] = {"cost_usd": sum(c for c in costs if c is not None),
                     "cost_complete": all(e["cost_complete"] for e in effort[s]) and bool(effort[s]),
                     "runtime_seconds": sum(e["runtime_seconds"] or 0 for e in effort[s])}
        if full_by_system is not None:
            totals[s]["cost_per_full_statement_usd"] = (totals[s]["cost_usd"] / full_by_system[s]
                                                        if full_by_system[s] else None)
    out["totals"] = totals
    out["cost_ratio_adaptive_to_baseline"] = (totals["adaptive"]["cost_usd"] / totals["baseline"]["cost_usd"]
                                              if totals["baseline"]["cost_usd"] else None)
    variation = {}
    groups = defaultdict(list)
    for u in completed:
        groups[(u["question_id"], u["system"])].append(u)
    for (q, s), mine in sorted(groups.items()):
        sets = [set(u.get("evidence") or {}) for u in mine]
        overlaps = [len(a & b) / len(a | b) for a, b in combinations(sets, 2) if a | b]
        levels_seen = [(u.get("sufficiency") or {}).get("level") for u in sorted(mine, key=lambda u: u["run"])]
        entry = {"runs": len(mine), "mean_pairwise_overlap_of_evidence": sum(overlaps) / len(overlaps)
                 if overlaps else None, "levels": levels_seen, "level_stable": len(set(levels_seen)) == 1}
        if s == "adaptive":
            entry["subquestions_meeting_target"] = [(u.get("coverage") or {}).get("meeting") for u in mine]
        variation[f"{q}/{s}"] = entry
    out["variation_across_runs"] = variation
    return out


def judge_validation(key, human, judge_sample):
    if judge_sample is None:
        return None
    results = _results(judge_sample)
    support_pairs, relevance_pairs, multi = [], [], 0
    for item_id, ref in key["statements"].items():
        label, result = human["statements"].get(item_id), results.get(item_id)
        if label is None or result is None:
            continue
        support_pairs.append((label["support"], result["support"]))
        if len(ref["citation_ids"]) == 1:
            derived = DERIVED_RELEVANCE.get(label["support"])
            if derived is not None:
                relevance_pairs.append((derived, result["citation_relevance"][ref["citation_ids"][0]]))
        else:
            multi += 1
    sufficiency_pairs = [(human["sufficiency"][i]["agree"], results[i]["agree"])
                         for i in key["sufficiency"] if i in human["sufficiency"] and i in results]
    return {"claim_support": agreement(support_pairs, SUPPORT),
            "sufficiency": {**agreement(sufficiency_pairs, AGREE),
                            "note": "rests on at most one decision per run-1 report"},
            "citation_relevance": {"single_citation_statements": len(relevance_pairs),
                                   "rule": "human Full gives Relevant, None gives Irrelevant; Partial excluded",
                                   "per_class": precision_recall(relevance_pairs, RELEVANCE),
                                   "agreement": agreement(relevance_pairs, RELEVANCE)["agreement"],
                                   "multi_citation_statements_unvalidated": multi}}


def compute(units, key, human, judge_sample=None, judge_all=None, *, dry_run=False):
    primary_result, difference, interval = primary(key, human)
    precision_result = precision(units, judge_all)
    integrity_result = integrity(units)
    missing = Counter(m["kind"] for m in key.get("missing", []))
    return {
        "format": 1, "dry_run": dry_run,
        "primary_citation_recall": primary_result,
        "citation_precision_llm_judge": precision_result,
        "integrity": integrity_result,
        "decision": decision(primary_result, difference, interval, precision_result, integrity_result),
        "missing_statement_types": {"by_type": {k: missing.get(k, 0) for k in saved_runs.KINDS},
                                    "entries": key.get("missing", [])},
        "sufficiency_excluded": key.get("sufficiency_excluded", []),
        "review_problems": human.get("problems", []),
        "secondary": secondary(units, key, human, judge_all),
        "llm_judge_validation": judge_validation(key, human, judge_sample),
    }


# --- Output -------------------------------------------------------------------

def _pct(value):
    return "n/a" if value is None else f"{100 * value:.1f}%"


def summary_markdown(results):
    p = results["primary_citation_recall"]
    d = results["decision"]
    lines = ["# Experiment analysis", ""]
    if results["dry_run"]:
        lines += ["**DRY RUN: not experiment data.** A pipeline check only.", ""]
    lines += [f"**Outcome: {d['outcome']}.**", "", "## Primary measure: citation recall (human, pooled)", "",
              "| System | Full | Reviewed | Citation recall | 95% Wilson interval |", "|---|---|---|---|---|"]
    for s in SYSTEMS:
        r = p["systems"][s]
        ci = "n/a" if r["wilson_95"] is None else f"{_pct(r['wilson_95'][0])} to {_pct(r['wilson_95'][1])}"
        lines.append(f"| {s} | {r['full']} | {r['reviewed']} | {_pct(r['recall'])} | {ci} |")
    diff = p["difference_pp"]
    ci = p["newcombe_95_pp"]
    lines += ["", f"Difference (adaptive minus baseline): "
              + ("n/a" if diff is None else f"{diff:.1f} percentage points")
              + ("" if ci is None else f"; 95% Newcombe interval {ci[0]:.1f} to {ci[1]:.1f}."), "",
              "## Decision rule", "", "| Condition | Value | Met |", "|---|---|---|"]
    c = d["conditions"]
    lines.append(f"| Recall at least {MARGIN_PP} points higher | "
                 + ("n/a" if diff is None else f"{diff:.1f} points") + f" | {c['recall_margin']['met']} |")
    lines.append(f"| Citation precision not lower (LLM judge) | adaptive {_pct(c['precision_not_lower']['adaptive'])}, "
                 f"baseline {_pct(c['precision_not_lower']['baseline'])} | {c['precision_not_lower']['met']} |")
    lines.append(f"| No integrity failures | {len(c['no_integrity_failures']['failures'])} failure(s) | "
                 f"{c['no_integrity_failures']['met']} |")
    lines.append(f"| Higher on at least {QUESTIONS_REQUIRED} questions | "
                 f"{c['per_question']['adaptive_higher_on']} | {c['per_question']['met']} |")
    lines += ["", "## Per question", "", "| Question | Adaptive | Baseline | Adaptive higher |", "|---|---|---|---|"]
    for q, r in p["per_question"].items():
        lines.append(f"| {q} | {r['adaptive']['full']}/{r['adaptive']['reviewed']} | "
                     f"{r['baseline']['full']}/{r['baseline']['reviewed']} | {r['adaptive_higher']} |")
    missing = results["missing_statement_types"]["by_type"]
    lines += ["", "Missing statement types (recorded, not substituted): "
              + (", ".join(f"{k} {v}" for k, v in missing.items() if v) or "none") + "."]
    validation = results["llm_judge_validation"]
    if validation:
        cs = validation["claim_support"]
        lines += ["", "## LLM judge against the human labels", "",
                  f"- Claim support: agreement {_pct(cs['agreement'])} on {cs['n']} statements; Cohen's kappa "
                  + ("n/a" if cs["cohen_kappa"] is None else f"{cs['cohen_kappa']:.2f}"),
                  f"- Sufficiency: agreement {_pct(validation['sufficiency']['agreement'])} on "
                  f"{validation['sufficiency']['n']} decisions",
                  f"- Citation relevance: {validation['citation_relevance']['single_citation_statements']} "
                  f"single-citation statements; "
                  f"{validation['citation_relevance']['multi_citation_statements_unvalidated']} multi-citation "
                  "statements unvalidated"]
    if results["review_problems"]:
        lines += ["", f"Review problems: {len(results['review_problems'])} (see results.json)."]
    return "\n".join(lines) + "\n"


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() if path else None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--experiment", type=Path)
    source.add_argument("--comparison", type=Path, action="append", help="Dry run: run_comparison directories.")
    parser.add_argument("--sheet", type=Path, required=True, help="The completed review sheet.")
    parser.add_argument("--key", type=Path, required=True)
    parser.add_argument("--judge-sample", type=Path)
    parser.add_argument("--judge-all", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--allow-incomplete", action="store_true",
                        help="Analyse even if some items are not scored (dry run only).")
    args = parser.parse_args(argv)
    if args.experiment:
        try:
            manifest, units = saved_runs.load_experiment(args.experiment)
        except ValueError as error:
            parser.error(str(error))
        dry_run = manifest.get("dry_run", True)
    else:
        units, dry_run = saved_runs.load_comparisons(args.comparison), True
    key = json.loads(args.key.read_text(encoding="utf-8"))
    human = read_sheet(args.sheet)
    unscored = [p for p in human["problems"] if p["problem"] in ("not_scored", "invalid_value")]
    if unscored and not args.allow_incomplete:
        parser.error(f"{len(unscored)} item(s) are not scored or have an invalid value; see the sheet.")
    load = lambda path: json.loads(path.read_text(encoding="utf-8")) if path else None
    judge_sample, judge_all = load(args.judge_sample), load(args.judge_all)
    for name, data in (("--judge-sample", judge_sample), ("--judge-all", judge_all)):
        # Older judge files (format 1) have no status; they were only written complete.
        if data is not None and data.get("status", "complete") != "complete":
            parser.error(f"{name}: the judge run is not complete (status {data['status']}); "
                         "resume it with report_judge.py --resume first.")
    results = compute(units, key, human, judge_sample, judge_all, dry_run=dry_run)
    results["inputs"] = {"sheet_sha256": _sha(args.sheet), "key_sha256": _sha(args.key),
                         "judge_sample_sha256": _sha(args.judge_sample), "judge_all_sha256": _sha(args.judge_all)}
    args.output_dir.mkdir(parents=True, exist_ok=False)
    (args.output_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
    (args.output_dir / "summary.md").write_text(summary_markdown(results), encoding="utf-8")
    print(f"Outcome: {results['decision']['outcome']}. Results: {args.output_dir / 'results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
