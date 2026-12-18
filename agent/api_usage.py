# Centralised API usage tracking for the research agent and the baseline.

import json
from dataclasses import dataclass
from time import perf_counter


class BudgetExceededError(Exception):
    """Raised when the agent cannot make another API call."""
    pass


@dataclass(frozen=True)
class UsageLimits:
    # The single source of default limits for every entry point (R-009). Values
    # are sized for the planned experiment; evaluation/simulate_budget.py shows
    # that 100,000 tokens lets the default 3 iterations complete (ADR-002).
    # Limits are application safeguards, not provider or account spending caps.
    max_iterations: int = 3
    max_api_calls: int = 40
    max_tokens: int = 100_000
    max_results_per_query: int = 3


DEFAULT_LIMITS = UsageLimits()


# One price table shared by both workflows, so their costs are comparable (R-012).
# List prices per 1M tokens; a cost computed from them is an estimate, not a
# billing figure. Keyed by model so that ADR-003 can add the next model.
MODEL_PRICES = {
    "gpt-4o-mini": {
        "input_usd_per_million": 0.15,
        "cached_input_usd_per_million": 0.075,
        "output_usd_per_million": 0.60,
        "source": "https://developers.openai.com/api/docs/models/gpt-4o-mini",
        "checked": "2026-12-17",
    },
}
COST_NOTE = ("Estimated from list prices (see source and check date); "
             "not a billing figure. OpenAlex requests are not priced.")

COMPONENTS = ("input_parser", "planner_initial", "planner_requery", "screening",
              "assessment", "openalex", "baseline_synthesis")
TOKEN_FIELDS = ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_tokens")


def _count(value):
    # Only real integers count. A missing field (or a test double's placeholder)
    # must stay None, never 0, so missing usage is distinguishable from zero.
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _get(obj, *path):
    for name in path:
        if obj is None:
            return None
        obj = obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)
    return obj


def usage_fields(usage):
    """Normalise Responses-API and Chat-Completions usage into ledger fields."""
    first = lambda *values: next((v for v in values if v is not None), None)
    return {
        "input_tokens": first(_count(_get(usage, "input_tokens")), _count(_get(usage, "prompt_tokens"))),
        "output_tokens": first(_count(_get(usage, "output_tokens")), _count(_get(usage, "completion_tokens"))),
        "total_tokens": _count(_get(usage, "total_tokens")),
        "cached_input_tokens": first(_count(_get(usage, "input_tokens_details", "cached_tokens")),
                                     _count(_get(usage, "prompt_tokens_details", "cached_tokens"))),
        "reasoning_tokens": first(_count(_get(usage, "output_tokens_details", "reasoning_tokens")),
                                  _count(_get(usage, "completion_tokens_details", "reasoning_tokens"))),
    }


def request_bytes(input_messages, text_format=None):
    """UTF-8 size of what is sent: the serialised input plus the response schema."""
    size = len(json.dumps(input_messages, ensure_ascii=False).encode())
    if text_format is not None:
        size += len(json.dumps(text_format.model_json_schema(), ensure_ascii=False).encode())
    return size


def record_tokens(record):
    """Tokens a ledger record counts towards the budget."""
    if record.get("total_tokens") is not None:
        return record["total_tokens"]
    if record.get("input_tokens") is not None and record.get("output_tokens") is not None:
        return record["input_tokens"] + record["output_tokens"]
    return 0


def record_cost(record):
    """List-price cost of one LLM record, or None when it cannot be priced."""
    prices = MODEL_PRICES.get(record.get("model"))
    if prices is None or record.get("usage_estimated"):
        return None
    if record.get("input_tokens") is None or record.get("output_tokens") is None:
        return None
    cached = record.get("cached_input_tokens") or 0
    return ((record["input_tokens"] - cached) * prices["input_usd_per_million"]
            + cached * prices["cached_input_usd_per_million"]
            + record["output_tokens"] * prices["output_usd_per_million"]) / 1_000_000


def summarise_ledger(ledger):
    """Per-component totals; the unbudgeted input parser stays visible but separate."""
    components = {}
    for record in ledger:
        item = components.setdefault(record["component"], {
            "budgeted": record.get("budgeted", True), "calls": 0, "total_tokens": 0,
            **{field: None for field in TOKEN_FIELDS}, "latency_seconds": 0.0,
            "estimated_cost_usd": None, "cost_complete": True, "usage_estimated_calls": 0,
        })
        item["calls"] += 1
        item["total_tokens"] += record_tokens(record)
        for field in TOKEN_FIELDS:
            if record.get(field) is not None:
                item[field] = (item[field] or 0) + record[field]
        item["latency_seconds"] = round(item["latency_seconds"] + (record.get("latency_seconds") or 0.0), 6)
        item["usage_estimated_calls"] += bool(record.get("usage_estimated"))
        if record.get("model") is not None:
            cost = record_cost(record)
            if cost is None:
                item["cost_complete"] = False
            else:
                item["estimated_cost_usd"] = (item["estimated_cost_usd"] or 0.0) + cost

    def total(items):
        costs = [i["estimated_cost_usd"] for i in items if i["estimated_cost_usd"] is not None]
        return {"calls": sum(i["calls"] for i in items),
                "total_tokens": sum(i["total_tokens"] for i in items),
                "latency_seconds": round(sum(i["latency_seconds"] for i in items), 6),
                "estimated_cost_usd": sum(costs) if costs else None,
                "cost_complete": all(i["cost_complete"] for i in items)}

    models = sorted({r["model"] for r in ledger if r.get("model")})
    return {
        "components": components,
        "budgeted_total": total([i for i in components.values() if i["budgeted"]]),
        "unbudgeted_total": total([i for i in components.values() if not i["budgeted"]]),
        "run_total": total(list(components.values())),
        "prices": {m: {k: MODEL_PRICES[m][k] for k in ("source", "checked")}
                   for m in models if m in MODEL_PRICES},
        "cost_note": COST_NOTE,
    }


def cost_line(summary):
    """One plain-language cost statement, always with the price source and date."""
    run = (summary or {}).get("run_total") or {}
    cost = run.get("estimated_cost_usd")
    prices = "; ".join(f"{model}: {info['source']} (checked {info['checked']})"
                       for model, info in (summary or {}).get("prices", {}).items()) or "no priced model"
    amount = "unknown" if cost is None else f"${cost:.4f}" + ("" if run.get("cost_complete") else " (incomplete)")
    return f"Estimated LLM cost: {amount}. Prices: {prices}. {COST_NOTE}"


def usage_report_lines(summary):
    """Markdown table of usage by component, shared by both reports (R-012)."""
    if not summary or not summary.get("components"):
        return ["No API usage was recorded."]
    show = lambda value: "n/a" if value is None else str(value)
    money = lambda value: "unknown" if value is None else f"{value:.4f}"
    lines = ["| Component | Budgeted | Calls | Input tokens | Cached input | Output tokens | Reasoning | Latency (s) | Est. cost (USD) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for name in COMPONENTS:
        item = summary["components"].get(name)
        if item is None:
            continue
        cost = item["estimated_cost_usd"] if item["cost_complete"] else None
        lines.append(f"| {name} | {'yes' if item['budgeted'] else 'no'} | {item['calls']} | "
                     f"{show(item['input_tokens'])} | {show(item['cached_input_tokens'])} | "
                     f"{show(item['output_tokens'])} | {show(item['reasoning_tokens'])} | "
                     f"{item['latency_seconds']:.2f} | {'n/a' if name == 'openalex' else money(cost)} |")
    budgeted, unbudgeted = summary["budgeted_total"], summary["unbudgeted_total"]
    lines.extend(["", f"- Budgeted calls: {budgeted['calls']}, tokens: {budgeted['total_tokens']}."])
    if unbudgeted["calls"]:
        lines.append(f"- Not budgeted (input parser, R-011): {unbudgeted['calls']} call(s), "
                     f"{unbudgeted['total_tokens']} tokens, estimated cost USD {money(unbudgeted['estimated_cost_usd'])}.")
    lines.append(f"- {cost_line(summary)}")
    lines.append("- Missing usage figures are shown as n/a, not zero.")
    return lines


class APIUsageTracker:
    """Record every API attempt in a ledger; budget totals are derived from it."""

    def __init__(self, execution_state: dict, limits: UsageLimits):
        self.execution = execution_state
        self.limits = limits
        self.iteration = None
        self.execution.setdefault("usage_ledger", [])
        if self.execution["usage_ledger"]:
            self._refresh()

    @property
    def ledger(self):
        return self.execution["usage_ledger"]

    def check_budget(self):
        """Check whether another API request is permitted."""

        if self.execution["api_calls"] >= self.limits.max_api_calls:
            raise BudgetExceededError("API call limit reached.")

        if self.execution["tokens_used"] >= self.limits.max_tokens:
            raise BudgetExceededError("Token limit reached.")

    def record(self, component, *, model=None, attempt=1, status="ok", latency_seconds=None,
               usage=None, request_bytes=None, estimated_tokens=None, budgeted=True,
               usage_estimated=False, reason=None):
        """Append one attempt and re-derive the run totals from the whole ledger."""
        if component not in COMPONENTS:
            raise ValueError(f"Unknown usage component: {component}")
        fields = usage_fields(usage)
        if usage_estimated:
            # The SDK raised before reporting usage; count the estimate, flagged.
            fields = {**{k: None for k in fields}, "total_tokens": estimated_tokens}
        record = {"component": component, "iteration": self.iteration, "model": model,
                  "attempt": attempt, "status": status, "reason": reason,
                  "latency_seconds": None if latency_seconds is None else round(latency_seconds, 6),
                  **fields, "request_bytes": request_bytes, "estimated_tokens": estimated_tokens,
                  "budgeted": budgeted, "usage_estimated": usage_estimated}
        self.ledger.append(record)
        self._refresh()
        return record

    def _refresh(self):
        budgeted = [r for r in self.ledger if r.get("budgeted", True)]
        self.execution["api_calls"] = len(budgeted)
        self.execution["tokens_used"] = sum(record_tokens(r) for r in budgeted)
        self.execution["api_latency_seconds"] = round(
            sum(r.get("latency_seconds") or 0.0 for r in self.ledger), 6)
        self.execution["usage_summary"] = summarise_ledger(self.ledger)

    def record_openalex_call(self):
        """Record one OpenAlex request without timing (kept for simple callers)."""
        self.record("openalex")

    def remaining_api_calls(self):
        return max(
            0,
            self.limits.max_api_calls - self.execution["api_calls"]
        )

    def remaining_tokens(self):
        return max(
            0,
            self.limits.max_tokens - self.execution["tokens_used"]
        )


def call_llm(tracker, component, create, *, model, input, text_format=None,
             estimated_tokens=None, budgeted=True, **kwargs):
    """Make one structured LLM call and record it in the ledger, whatever happens.

    `create` is the SDK method (e.g. client.responses.parse). Latency covers the
    call only. If the call raises, the attempt is still recorded, with the
    estimate as its usage when one was made (ADR-002), and the error re-raised.
    """
    size = request_bytes(input, text_format)
    arguments = {"model": model, "input": input, **kwargs}
    if text_format is not None:
        arguments["text_format"] = text_format
    if tracker is not None and budgeted:
        tracker.check_budget()
    started = perf_counter()
    try:
        response = create(**arguments)
    except Exception as error:
        if tracker is not None:
            tracker.record(component, model=model, status=type(error).__name__,
                           latency_seconds=perf_counter() - started, request_bytes=size,
                           estimated_tokens=estimated_tokens, budgeted=budgeted,
                           usage_estimated=estimated_tokens is not None)
        raise
    latency = perf_counter() - started
    if tracker is not None:
        status = getattr(response, "status", None)
        tracker.record(component, model=model,
                       status="ok" if status in (None, "completed") else str(status),
                       reason=_get(response, "incomplete_details", "reason") if status not in (None, "completed") else None,
                       latency_seconds=latency, usage=getattr(response, "usage", None),
                       request_bytes=size, estimated_tokens=estimated_tokens, budgeted=budgeted)
    return response
