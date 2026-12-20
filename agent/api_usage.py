# Centralised API usage tracking for the research agent and the baseline.

import json
import math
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


class IncompleteResponseError(Exception):
    """A final-call response that must not be used (truncated, incomplete or invalid)."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


# Estimation settings (ADR-002). The final call (adaptive assessment or baseline
# synthesis) is also capped at this output size; one shared value keeps both
# systems' final calls alike. Raised from 4,000 for a reasoning model, whose
# reasoning tokens count as output (ADR-005).
FINAL_CALL_MAX_OUTPUT_TOKENS = 6000
# Both systems write their final report from at most this many publications:
# the baseline selects them by a fixed rule, the adaptive agent passes its
# highest-scored screened-relevant ones (ADR-003).
FINAL_EVIDENCE_CAP = 9
# Planner and screening outputs are not capped, so these are allowances only:
# a call that exceeds its allowance is the remaining soft-limit risk.
PLANNER_OUTPUT_ALLOWANCE = 1500
SCREENING_OUTPUT_ALLOWANCE = 2000
# Message framing that is not part of the serialised request.
FRAMING_MARGIN_BYTES = 1024
# Calibrated estimates multiply the largest observed tokens-per-byte ratio by
# this factor; it is the safety margin for a call whose ratio is higher than
# any seen so far (calibrated estimates are not guaranteed bounds).
ESTIMATE_SAFETY_FACTOR = 1.5
# Size assumed for a publication not yet seen, before any is screened: a
# 300-word abstract plus title, findings and gaps (assessment), or plus title
# and subquestions (screening).
DEFAULT_ASSESSMENT_PUBLICATION_BYTES = 4000
DEFAULT_SCREENING_PUBLICATION_BYTES = 3000
# Calls with the same kind of content share a ratio: screening, assessment and
# baseline synthesis all send titles and abstracts.
RATIO_KIND = {"planner_initial": "planner", "planner_requery": "planner",
              "screening": "evidence", "assessment": "evidence", "baseline_synthesis": "evidence"}


def estimate_tokens(size, output_allowance, ratio=None):
    """Estimated total tokens for one LLM call (ADR-002).

    Without an observed ratio, the request bytes are used as tokens. That is a
    guaranteed upper bound for byte-level BPE tokenizers, because every token
    encodes at least one byte; English text averages about 3-4 bytes per token,
    so it over-estimates several-fold. With a ratio, the estimate is calibrated
    (bytes x ratio x safety factor) and is no longer guaranteed. Output is
    always counted at its full allowance.
    """
    input_bytes = size + FRAMING_MARGIN_BYTES
    if ratio is None:
        return input_bytes + output_allowance
    return math.ceil(input_bytes * ratio * ESTIMATE_SAFETY_FACTOR) + output_allowance


def require_complete(response):
    """Reject a final-call response unless it is complete and parsed (ADR-002).

    The SDK can return output_parsed for an 'incomplete' response whose cut-off
    text happens to be valid JSON (see the SDK probe evidence), so the status
    is checked explicitly.
    """
    status = getattr(response, "status", None)
    if status != "completed":
        reason = _get(response, "incomplete_details", "reason")
        raise IncompleteResponseError(f"response status {status!r}" + (f" ({reason})" if reason else ""))
    if getattr(response, "output_parsed", None) is None:
        raise IncompleteResponseError("response contained no parsed result")
    return response.output_parsed


# The one model every LLM call uses, in both workflows, so that their results
# and costs stay comparable (the same single-source rule as R-009).
DEFAULT_MODEL = "gpt-6-luna"
# "none", because the model rejects temperature 0 at its default effort,
# "medium" (live trial, R-016). Sent explicitly with every call, so the setting
# is recorded and cannot change silently with the API's default (ADR-005).
REASONING_EFFORT = "none"
REASONING = {"effort": REASONING_EFFORT}

# One price table shared by both workflows, so their costs are comparable (R-012).
# List prices per 1M tokens; a cost computed from them is an estimate, not a
# billing figure. Keyed by model, so a model change adds a row (ADR-005). These
# are the Standard short-context rates; prompts over 272K input tokens cost
# more, but no request here comes near that size.
MODEL_PRICES = {
    "gpt-6-luna": {
        "input_usd_per_million": 0.10,
        "cached_input_usd_per_million": 0.01,
        "output_usd_per_million": 0.50,
        "source": "https://developers.openai.com/api/docs/models/gpt-6-luna",
        "checked": "2026-12-19",
    },
    # The offline LLM judge (ADR-003), never used inside a run. Cache writes
    # (1.25x input) are not modelled, because the API reports cached reads but
    # not writes; any tokens written are priced at the input rate, so the
    # estimate can understate input cost by at most a quarter.
    "gpt-6-sol": {
        "input_usd_per_million": 2.00,
        "cached_input_usd_per_million": 0.20,
        "output_usd_per_million": 10.00,
        "source": "https://developers.openai.com/api/docs/models/gpt-6-sol",
        "checked": "2026-12-20",
    },
}
COST_NOTE = ("Estimated from list prices (see source and check date); "
             "not a billing figure. OpenAlex and Crossref requests are not priced here.")

# report_judge is the offline LLM judge (ADR-003): it runs after the experiment,
# never inside a run, and keeps its own ledger.
COMPONENTS = ("input_parser", "planner_initial", "planner_requery", "screening",
              "assessment", "openalex", "baseline_synthesis", "crossref", "report_judge")
# Request-only services: recorded with latency but never priced or budgeted (ADR-004).
UNPRICED = ("openalex", "crossref")
UNBUDGETED_NOTES = {"input_parser": "input parser, R-011", "crossref": "Crossref lookups, ADR-004"}
# The verifier's requests come after the run time is measured, so they are kept
# out of the run's API latency and reported with the verification time (R-018).
VERIFICATION_COMPONENTS = ("crossref",)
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
            "estimate_check": {"calls": 0, "estimated_tokens": 0, "actual_tokens": 0,
                               "exceeded_calls": 0, "max_actual_to_estimate": None},
        })
        item["calls"] += 1
        item["total_tokens"] += record_tokens(record)
        for field in TOKEN_FIELDS:
            if record.get(field) is not None:
                item[field] = (item[field] or 0) + record[field]
        item["latency_seconds"] = round(item["latency_seconds"] + (record.get("latency_seconds") or 0.0), 6)
        item["usage_estimated_calls"] += bool(record.get("usage_estimated"))
        # Only calls with an estimate and reported usage can test the estimator;
        # a stand-in estimate compared with itself would hide misses (ADR-002).
        if record.get("estimated_tokens") and not record.get("usage_estimated") \
                and record.get("total_tokens") is not None:
            check, actual = item["estimate_check"], record["total_tokens"]
            check["calls"] += 1
            check["estimated_tokens"] += record["estimated_tokens"]
            check["actual_tokens"] += actual
            check["exceeded_calls"] += actual > record["estimated_tokens"]
            ratio = round(actual / record["estimated_tokens"], 4)
            check["max_actual_to_estimate"] = max(ratio, check["max_actual_to_estimate"] or 0)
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
                     f"{item['latency_seconds']:.2f} | {'n/a' if name in UNPRICED else money(cost)} |")
    budgeted, unbudgeted = summary["budgeted_total"], summary["unbudgeted_total"]
    lines.extend(["", f"- Budgeted calls: {budgeted['calls']}, tokens: {budgeted['total_tokens']}."])
    if unbudgeted["calls"]:
        names = "; ".join(UNBUDGETED_NOTES.get(name, name) for name in COMPONENTS
                          if name in summary["components"] and not summary["components"][name]["budgeted"])
        lines.append(f"- Not budgeted ({names}): {unbudgeted['calls']} call(s), "
                     f"{unbudgeted['total_tokens']} tokens, estimated cost USD {money(unbudgeted['estimated_cost_usd'])}.")
    lines.append(f"- {cost_line(summary)}")
    lines.append("- Missing usage figures are shown as n/a, not zero.")
    lines.extend(estimate_check_lines(summary))
    return lines


def estimate_check_lines(summary):
    """Estimated versus actual tokens per component: the trial-run check (ADR-002)."""
    rows = [(name, summary["components"][name]["estimate_check"]) for name in COMPONENTS
            if name in summary["components"]
            and summary["components"][name].get("estimate_check", {}).get("calls")]
    if not rows:
        return []
    lines = ["", "| Component | Calls with estimate | Estimated tokens | Actual tokens | Exceeded | Max actual/estimate |",
             "|---|---|---|---|---|---|"]
    for name, check in rows:
        lines.append(f"| {name} | {check['calls']} | {check['estimated_tokens']} | {check['actual_tokens']} | "
                     f"{check['exceeded_calls']} | {check['max_actual_to_estimate']} |")
    lines.append(f"- {estimate_check_line(summary)}")
    return lines


def estimate_check_line(summary):
    """One-line verdict: did any actual usage exceed its estimate?"""
    checks = [item["estimate_check"] for item in (summary or {}).get("components", {}).values()
              if item.get("estimate_check", {}).get("calls")]
    if not checks:
        return "Estimate check: no estimated calls with reported usage."
    calls = sum(c["calls"] for c in checks)
    exceeded = sum(c["exceeded_calls"] for c in checks)
    worst = max(c["max_actual_to_estimate"] for c in checks)
    return (f"Estimate check: actual tokens exceeded the estimate in {exceeded} of {calls} calls "
            f"(largest actual/estimate {worst}).")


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
            sum(r.get("latency_seconds") or 0.0 for r in self.ledger
                if r.get("component") not in VERIFICATION_COMPONENTS), 6)
        self.execution["usage_summary"] = summarise_ledger(self.ledger)

    def observed_ratio(self, component):
        """Largest observed input-tokens-per-request-byte ratio, read from the ledger.

        Uses calls with the same kind of content when there are any, otherwise
        any observed LLM call; None before any call has been observed.
        """
        ratios = {}
        for r in self.ledger:
            kind = RATIO_KIND.get(r["component"])
            if (kind and r.get("input_tokens") is not None and r.get("request_bytes")
                    and not r.get("usage_estimated")):
                ratio = r["input_tokens"] / (r["request_bytes"] + FRAMING_MARGIN_BYTES)
                ratios[kind] = max(ratios.get(kind, 0.0), ratio)
        kind = RATIO_KIND.get(component)
        if kind in ratios:
            return ratios[kind]
        return max(ratios.values()) if ratios else None

    def estimate(self, component, size, output_allowance):
        return estimate_tokens(size, output_allowance, self.observed_ratio(component))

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
