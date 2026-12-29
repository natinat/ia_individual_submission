"""Compare the human citation labels with the LLM judge's (R-025).

Offline: reads only committed evidence files in this folder and in ../judge/,
and writes comparison.json next to this script. Run from the repository root:

    .venv/bin/python evidence/experiment-v1/citation-review/compare_citations.py
"""
import collections
import hashlib
import json
import math
from pathlib import Path

import openpyxl

HERE = Path(__file__).resolve().parent
SHEET = HERE / "citation_sheet_labelled.xlsx"
KEY = HERE / "citation_key.json"
JUDGE = HERE.parent / "judge" / "judge_sample.json"
OUT = HERE / "comparison.json"
LABELS = ("Relevant", "Irrelevant")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson(k, n, z=1.959964):
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(centre - half, 4), round(centre + half, 4)


def cohen_kappa(pairs):
    n = len(pairs)
    observed = sum(h == j for h, j in pairs) / n
    human = collections.Counter(h for h, _ in pairs)
    judge = collections.Counter(j for _, j in pairs)
    expected = sum(human[l] * judge[l] for l in LABELS) / (n * n)
    # Kappa is 0/0 when both raters use a single category: report it as
    # undefined rather than as 1 or 0, which would overstate or understate.
    if expected == 1:
        return None, observed, expected
    return (observed - expected) / (1 - expected), observed, expected


def main():
    key = {e["item_id"]: e for e in json.loads(KEY.read_text())["key"]}
    judge = {r["item_id"]: r for r in json.loads(JUDGE.read_text())["results"]
             if r.get("kind") == "statement"}
    ws = openpyxl.load_workbook(SHEET)["Citations"]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    per_statement = collections.Counter(e["statement_item_id"] for e in key.values())

    records = []
    for row in rows:
        r = dict(zip(header, row))
        if not r["item_id"]:
            continue
        e = key[r["item_id"]]
        result = judge[e["statement_item_id"]]
        if result["status"] != "ok":
            raise SystemExit(f"judge result not ok for {e['statement_item_id']}")
        records.append({
            "item_id": r["item_id"],
            "statement_item_id": e["statement_item_id"],
            "publication_id": e["publication_id"],
            "multi_citation": per_statement[e["statement_item_id"]] > 1,
            "human": r["relevance"],
            "judge": result["citation_relevance"][e["publication_id"]],
            "human_justification": r["justification"] or "",
        })
    if any(r["human"] not in LABELS or r["judge"] not in LABELS for r in records):
        raise SystemExit("unlabelled or unknown label")

    def summary(subset):
        pairs = [(r["human"], r["judge"]) for r in subset]
        kappa, observed, expected = cohen_kappa(pairs)
        relevant = sum(r["human"] == "Relevant" for r in subset)
        return {
            "pairs": len(pairs),
            "confusion_human_by_judge": {
                h: {j: sum(p == (h, j) for p in pairs) for j in LABELS} for h in LABELS},
            "agreement": round(observed, 4),
            "expected_agreement": round(expected, 4),
            "cohen_kappa": None if kappa is None else round(kappa, 4),
            "human_precision": {"relevant": relevant, "total": len(pairs),
                                "rate": round(relevant / len(pairs), 4),
                                "wilson_95": wilson(relevant, len(pairs))},
        }

    out = {
        "format": "citation-comparison-v1",
        "inputs": {p.name: sha256(p) for p in (SHEET, KEY, JUDGE)},
        "all": summary(records),
        "single_citation": summary([r for r in records if not r["multi_citation"]]),
        "multi_citation": summary([r for r in records if r["multi_citation"]]),
        "disagreements": [r for r in records if r["human"] != r["judge"]],
        "with_justification": [r for r in records if r["human_justification"].strip()],
    }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out["all"], indent=2))


if __name__ == "__main__":
    main()
