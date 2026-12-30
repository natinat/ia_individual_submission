"""Secondary analysis of experiment v1 (experiment report, "Secondary analysis").

Two calculations the plan (ADR-003) did not fix in advance, so they are
reported apart from the primary measure and change no decision:

1. Sensitivity analysis: citation recall from the human review with
   Partial counted as supported (Full + Partial over reviewed).
2. LLM-assessed citation recall: the share of statements the LLM judge
   scored Full over all 288 statements of all 24 runs.

Offline, no API calls. It reuses the interval functions of the analysis
(evaluation/experiment/analyse.py), so the intervals are computed the same
way as the primary measure. Run from the repository root:

    .venv/bin/python evidence/experiment-v1/analysis/secondary_analysis.py

Writes secondary_analysis.json next to this script.
"""
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
# Run as a file, Python puts only this folder on the path; the analysis
# functions live in the repository package, so the root is added.
sys.path.insert(0, str(ROOT))

from evaluation.experiment.analyse import SYSTEMS, newcombe, read_sheet, wilson  # noqa: E402

HERE = Path(__file__).resolve().parent
EXPERIMENT = ROOT / "evidence/experiment-v1"
SHEET = EXPERIMENT / "review/review_sheet.xlsx"
KEY = EXPERIMENT / "review/review_key.json"
JUDGE_ALL = EXPERIMENT / "judge/judge_all.json"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary(counts):
    """counts: {system: [k, n]} -> shares, Wilson intervals and the difference."""
    systems = {}
    for s in SYSTEMS:
        k, n = counts[s]
        low, high = wilson(k, n)
        systems[s] = {"supported": k, "n": n, "share_pct": round(100 * k / n, 1),
                      "wilson_95_pct": [round(100 * low, 1), round(100 * high, 1)]}
    (ka, na), (kb, nb) = counts["adaptive"], counts["baseline"]
    low, high = newcombe(ka, na, kb, nb)
    return {"systems": systems,
            "difference_pp": round(100 * (ka / na - kb / nb), 1),
            "newcombe_95_pp": [round(100 * low, 1), round(100 * high, 1)]}


def sensitivity():
    key = json.loads(KEY.read_text(encoding="utf-8"))
    human = read_sheet(SHEET)
    by_system = defaultdict(lambda: [0, 0])
    by_question = defaultdict(lambda: [0, 0])
    for item_id, ref in key["statements"].items():
        label = human["statements"].get(item_id)
        if label is None:
            continue
        supported = label["support"] in ("Full", "Partial")
        for bucket in (by_system[ref["system"]], by_question[(ref["question_id"], ref["system"])]):
            bucket[0] += supported
            bucket[1] += 1
    out = summary(by_system)
    out["per_question"] = {q: {s: f"{by_question[(q, s)][0]} of {by_question[(q, s)][1]}" for s in SYSTEMS}
                           for q in sorted({q for q, _ in by_question})}
    return out


def llm_all():
    judge = json.loads(JUDGE_ALL.read_text(encoding="utf-8"))
    by_system = defaultdict(lambda: [0, 0])
    by_question = defaultdict(lambda: [0, 0])
    labels = defaultdict(lambda: defaultdict(int))
    for r in judge["results"]:
        if r.get("kind") != "statement" or r.get("status") != "ok":
            continue
        question, _run, system = r["unit"].split("/")
        full = r["support"] == "Full"
        labels[system][r["support"]] += 1
        for bucket in (by_system[system], by_question[(question, system)]):
            bucket[0] += full
            bucket[1] += 1
    out = summary(by_system)
    out["labels"] = {s: dict(labels[s]) for s in SYSTEMS}
    out["per_question"] = {q: {s: f"{by_question[(q, s)][0]} of {by_question[(q, s)][1]}" for s in SYSTEMS}
                           for q in sorted({q for q, _ in by_question})}
    return out


def main():
    out = {
        "inputs": {str(p.relative_to(ROOT)): sha256(p) for p in (SHEET, KEY, JUDGE_ALL)},
        "sensitivity_partial_as_supported": sensitivity(),
        "llm_citation_recall_all_statements": llm_all(),
    }
    (HERE / "secondary_analysis.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "inputs"}, indent=1))


if __name__ == "__main__":
    main()
