"""Summarise R1's planner scores (R-026).

The group phase scored 16 planner cases but never summarised the scores
(docs/evaluation_history.md, step 6). This summarises them offline from the
committed annotated workbook. No API calls. Run from the repository root:

    .venv/bin/python evidence/group-phase-planner/summarise_planner_scores.py

Writes summary.json next to this script.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import mean

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
WORKBOOK = ROOT / "evaluation/data/human_annotations/planner/planner_R1.xlsx"
# The workbook's reference column names the first output file, but the planner
# outputs R1 scored are checked against both files, because the requeries were
# generated again after 32fb556 and only one version can have been scored.
OUTPUTS = {
    "first_run": ROOT / "evaluation/data/planner_evaluation_sample_evaluated.json",
    "requery_rerun": ROOT / "evaluation/data/planner_evaluation_sample_requery_evaluated.json",
}
CRITERIA = [
    "rq_alignment",
    "subquestion_coverage",
    "subquestion_distinctness",
    "query_usefulness",
    "requery_novelty",
]
STRUCTURAL = ["result_status", "query_count", "duplicate_query_count",
              "repeated_previous_query_count", "target_coverage"]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(value):
    # Blank and "N/A" mean not scored (the workbook's rule); never counted as 0.
    return None if value in (None, "", "N/A") else int(value)


def rows():
    ws = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=True)["Planner evaluation"]
    it = ws.iter_rows(values_only=True)
    header = next(it)
    return [dict(zip(header, r)) for r in it if any(v is not None for v in r)]


def queries(plan_queries):
    return [q["query"] for q in plan_queries or []]


def scored_version(sheet):
    """Which output file holds the plans R1 saw, case by case."""
    loaded = {}
    for name, path in OUTPUTS.items():
        outcomes = json.loads(path.read_text(encoding="utf-8"))["outcomes"]
        loaded[name] = {o["case"]: queries((o.get("plan") or {}).get("search_queries"))
                        for o in outcomes}
    result = {}
    for r in sheet:
        seen = queries(json.loads(r["returned_search_queries_json"]))
        result[r["case_name"]] = [n for n, cases in loaded.items()
                                  if cases.get(r["case_name"]) == seen]
    return result


def summarise(values):
    present = [v for v in values if v is not None]
    if not present:
        return {"n": 0}
    return {
        "n": len(present),
        "mean": round(mean(present), 2),
        "min": min(present),
        "distribution": dict(sorted(Counter(present).items())),
    }


def main():
    sheet = rows()
    by_mode = {}
    for mode in sorted({r["mode"] for r in sheet}):
        cases = [r for r in sheet if r["mode"] == mode]
        by_mode[mode] = {
            "cases": len(cases),
            "criteria": {c: summarise([score(r[f"human_{c}_1_5"]) for r in cases])
                         for c in CRITERIA},
        }
    below_5 = [
        {"case": r["case_name"], "criterion": c, "score": score(r[f"human_{c}_1_5"]),
         "rationale": r[f"human_{c}_rationale"]}
        for r in sheet for c in CRITERIA
        if score(r[f"human_{c}_1_5"]) is not None and score(r[f"human_{c}_1_5"]) < 5
    ]
    out = {
        "inputs": {str(p.relative_to(ROOT)): sha256(p)
                   for p in [WORKBOOK, *OUTPUTS.values()]},
        "reviewer": sorted({r["reviewer"] for r in sheet}),
        "review_dates": sorted({str(r["review_date"])[:10] for r in sheet}),
        "scored_output_version": scored_version(sheet),
        "structural": {k: dict(Counter(str(r[k]) for r in sheet)) for k in STRUCTURAL},
        "by_mode": by_mode,
        "scores_below_5": below_5,
        "per_case": {r["case_name"]: {c: score(r[f"human_{c}_1_5"]) for c in CRITERIA}
                     for r in sheet},
    }
    (HERE / "summary.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ["structural", "by_mode"]}, indent=1))


if __name__ == "__main__":
    main()
