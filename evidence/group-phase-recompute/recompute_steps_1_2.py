"""Recompute the figures in steps 1 and 2 of docs/evaluation_history.md (R-026).

Step 1: agreement of the relevance judge with R1 in relevance tests 1 to 3,
from the committed result files. Step 2: R1's sufficiency labels and the
agreement of the action-based assessment with R1's labels. Offline, no API
calls. Run from the repository root:

    .venv/bin/python evidence/group-phase-recompute/recompute_steps_1_2.py

Writes recompute.json next to this script.
"""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
DATA = ROOT / "evaluation/data"
RELEVANCE_TESTS = {
    "test_1": DATA / "relevance-test-1-results.csv",
    "test_2": DATA / "relevance-test-2-results.csv",
    "test_3_zero_shot": DATA / "relevance-test-3-zeroshots.results.csv",
    "test_3_few_shot": DATA / "relevance-test-3-fewshots.results.csv",
}
SUFFICIENCY = DATA / "screening_judge_deduplicated_76.xlsx"
ASSESSMENT = ROOT / "evaluation/data/human_annotations/assessment/assessment_R1.xlsx"
# Judge column -> R1 column, as named in the assessment workbook.
DECISIONS = {
    "revise_search - yes/no": "human_revise_search (yes/no)",
    "review_plan - yes/no": "human_revise_plan (yes/no)",
    "final_decision": "human_final_decision",
}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def flag(value):
    # The result files write booleans as True/False or 1/0.
    return str(value).strip().lower() in ("true", "1", "yes")


def relevance(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    c = Counter()
    exact = 0
    for r in rows:
        human, judge = flag(r["human_relevant"]), flag(r["predicted_relevant"])
        c[("tp" if judge else "fn") if human else ("fp" if judge else "tn")] += 1
        exact += int(float(r["human_relevance_score"])) == int(float(r["predicted_relevance_score"]))
    n = len(rows)
    precision = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else None
    recall = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else None
    return {
        "publications": n,
        "unique_publication_ids": len({r["publication_id"] for r in rows}),
        "confusion": {k: c[k] for k in ("tp", "fp", "fn", "tn")},
        "relevant_agreement": f"{c['tp'] + c['tn']} of {n}",
        "exact_score_agreement": f"{exact} of {n}",
        "precision": round(precision, 3) if precision is not None else None,
        "recall": round(recall, 3) if recall is not None else None,
    }


def sheet_rows(path, sheet):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)[sheet]
    it = ws.iter_rows(values_only=True)
    header = list(next(it))
    return [dict(zip(header, r)) for r in it if any(v not in (None, "") for v in r)]


def text(value):
    return "" if value is None else str(value).strip().lower()


def step_2():
    cases = sheet_rows(SUFFICIENCY, "Sufficiency evaluation sample")
    scored = [c for c in cases if c.get("human_sufficiency_score") not in (None, "")]
    rows = sheet_rows(ASSESSMENT, "Assessment evaluation")
    # A scenario counts only if both the judge and R1 gave a final decision.
    paired = [r for r in rows if text(r["final_decision"]) and text(r["human_final_decision"])]
    return {
        "sufficiency_cases": len(cases),
        "sufficiency_cases_scored_by_R1": len(scored),
        "assessment_scenarios": len(rows),
        "assessment_scenarios_with_judge_and_R1": len(paired),
        "assessment_agreement": {
            judge: f"{sum(text(r[judge]) == text(r[human]) for r in paired)} of {len(paired)}"
            for judge, human in DECISIONS.items()
        },
        "judge_final_decisions": dict(Counter(text(r["final_decision"]) for r in paired)),
        "R1_final_decisions": dict(Counter(text(r["human_final_decision"]) for r in paired)),
        "judge_review_plan": dict(Counter(text(r["review_plan - yes/no"]) for r in paired)),
        "R1_revise_plan": dict(Counter(text(r["human_revise_plan (yes/no)"]) for r in paired)),
        "R1_expected_new_subquestions_given": sum(
            1 for r in paired if text(r["human_expected_new_subquestions"])),
    }


def main():
    out = {
        "inputs": {str(p.relative_to(ROOT)): sha256(p)
                   for p in [*RELEVANCE_TESTS.values(), SUFFICIENCY, ASSESSMENT]},
        "step_1_relevance": {name: relevance(p) for name, p in RELEVANCE_TESTS.items()},
        "step_2": step_2(),
    }
    (HERE / "recompute.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "inputs"}, indent=1))


if __name__ == "__main__":
    main()
