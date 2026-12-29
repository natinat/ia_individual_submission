"""Compare the Screening Judge's relevance scores with R1's labels (R-026).

The group phase labelled two screening samples but never computed the
comparison (docs/evaluation_history.md, step 5). This computes it offline from
the committed annotated workbooks, which hold the judge's scores
(`current_relevance_1_4`) beside R1's labels. No API calls. Run from the
repository root:

    .venv/bin/python evidence/group-phase-screening/compare_screening.py

Writes comparison.json next to this script.
"""
import hashlib
import json
from pathlib import Path
from statistics import mean

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SAMPLES = {
    "bedtime": ROOT / "evaluation/data/human_annotations/screening/screening_bedtime.xlsx",
    "ai": ROOT / "evaluation/data/human_annotations/screening/screening_ai.xlsx",
}
# The rubric's threshold: a score of 3 or more is relevant (design report, Appendix H).
THRESHOLD = 3


def rows(path):
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True)["Screening annotations"]
    it = ws.iter_rows(values_only=True)
    header = next(it)
    return [dict(zip(header, r)) for r in it if any(v is not None for v in r)]


def score(value):
    # "N/A" means R1 judged the item not assessable; it is excluded, not scored.
    return None if value in (None, "", "N/A") else int(value)


def relevance(items):
    pairs = [(score(r["current_relevance_1_4"]), score(r["human_relevance_1_4"])) for r in items]
    excluded = sum(1 for j, h in pairs if j is None or h is None)
    pairs = [(j, h) for j, h in pairs if j is not None and h is not None]
    tp = sum(j >= THRESHOLD and h >= THRESHOLD for j, h in pairs)
    fp = sum(j >= THRESHOLD and h < THRESHOLD for j, h in pairs)
    fn = sum(j < THRESHOLD and h >= THRESHOLD for j, h in pairs)
    tn = sum(j < THRESHOLD and h < THRESHOLD for j, h in pairs)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (2 * precision * recall / (precision + recall)
          if precision and recall else None)
    r4 = lambda x: None if x is None else round(x, 4)
    return {
        "compared": len(pairs), "excluded_not_assessable": excluded,
        "confusion": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "precision": r4(precision), "recall": r4(recall), "f1": r4(f1),
        "relevant_agreement": f"{tp + tn} of {len(pairs)}",
        "exact_score_agreement": f"{sum(j == h for j, h in pairs)} of {len(pairs)}",
        "mean_absolute_error": r4(mean(abs(j - h) for j, h in pairs)),
        "judge_higher": sum(j > h for j, h in pairs),
        "judge_lower": sum(j < h for j, h in pairs),
    }


def quality(items, column):
    values = [score(r[column]) for r in items]
    scored = [v for v in values if v is not None]
    return {"scored": len(scored), "not_applicable": len(values) - len(scored),
            "mean": round(mean(scored), 2) if scored else None,
            "distribution": {str(k): scored.count(k) for k in range(1, 6)}}


def summary(items):
    return {"publications": len(items), "relevance": relevance(items),
            "findings_quality_1_5": quality(items, "human_findings_quality_1_5"),
            "gaps_quality_1_5": quality(items, "human_gaps_quality_1_5")}


def main():
    data = {name: rows(path) for name, path in SAMPLES.items()}
    out = {
        "format": "group-phase-screening-comparison-v1",
        "inputs": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in SAMPLES.values()},
        "threshold": THRESHOLD,
        "samples": {name: summary(items) for name, items in data.items()},
        "pooled": summary([r for items in data.values() for r in items]),
    }
    (HERE / "comparison.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
