"""Dry-run smoke calls for the offline judge (ADR-003): two live gpt-6-sol calls.

Run from the repository root:
    .venv/bin/python reports/dry-run-2026-12-19/smoke/smoke_judge.py

The calls go through report_judge.judge(), so the prompt, schema, model and
settings are the judge's own. One statement and one sufficiency decision are
sent, so that both schemas are exercised. The client is wrapped only to keep
the message of an error, which judge() records by type alone.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from agent.api_usage import summarise_ledger  # noqa: E402
from evaluation.experiment import report_judge  # noqa: E402

HERE = Path("reports/dry-run-2026-12-19")
errors = []


class KeepErrors:
    def __init__(self, client):
        self._parse = client.responses.parse
        self.responses = self

    def parse(self, **kwargs):
        try:
            return self._parse(**kwargs)
        except Exception as error:
            errors.append({"type": type(error).__name__, "message": str(error)})
            raise


items = report_judge.items_from_file(HERE / "review" / "review_items.json")
pair = [next(i for i in items if i["kind"] == "statement"), next(i for i in items if i["kind"] == "sufficiency")]
results, ledger = report_judge.judge(pair, client=KeepErrors(report_judge.make_client()))
output = {"created_at": datetime.now(timezone.utc).isoformat(), "model": report_judge.JUDGE_MODEL,
          "settings": report_judge.SETTINGS, "prompt_sha256": report_judge.PROMPT_SHA256,
          "estimate": report_judge.estimate(pair), "results": results, "errors": errors,
          "usage_summary": summarise_ledger(ledger), "usage_ledger": ledger}
target = HERE / "smoke" / "smoke_judge.json"
target.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
for r, entry in zip(results, ledger):
    print(r["item_id"], r["kind"], r["status"], "| call:", entry["status"], "| in", entry["input_tokens"],
          "cached", entry["cached_input_tokens"], "out", entry["output_tokens"], "reasoning", entry["reasoning_tokens"])
for e in errors:
    print("ERROR", e["type"], e["message"])
print("Cost:", output["usage_summary"]["run_total"])
print("Saved:", target)
