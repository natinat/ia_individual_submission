"""Verify a rendered draft and write a run's report artefacts (ADR-004).

Both systems call finalise_report, so they are checked by the same code and
produce the same files: report_draft.md (unverified), verification.json (every
issue, counted before any correction), report.md and report.html.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from agent.api_usage import APIUsageTracker, UsageLimits
from agent.crossref import code_version
from agent.report_html import adaptive_view, baseline_view, render_html
from agent.verifier import (adaptive_inputs, baseline_inputs, crossref_client, failed_verification,
                            verification_section, verify)


def _write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def resources_used(execution):
    """What the run actually consumed, from the usage ledger, to set beside the limits."""
    summary = execution.get("usage_summary") or {}
    components = summary.get("components") or {}
    budgeted = summary.get("budgeted_total") or {}
    run = summary.get("run_total") or {}
    cost = run.get("estimated_cost_usd")
    parts = [f"API calls {budgeted.get('calls', execution.get('api_calls', 0))}",
             f"tokens {budgeted.get('total_tokens', execution.get('tokens_used', 0))}"]
    unbudgeted = summary.get("unbudgeted_total") or {}
    llm_unbudgeted = sum(v["calls"] for k, v in components.items() if not v["budgeted"] and k != "crossref")
    if llm_unbudgeted:
        parts.append(f"unbudgeted LLM calls {llm_unbudgeted} ({unbudgeted.get('total_tokens', 0)} tokens)")
    parts.append(f"OpenAlex requests {components.get('openalex', {}).get('calls', 0)}")
    parts.append(f"Crossref requests {components.get('crossref', {}).get('calls', 0)}")
    parts.append("estimated cost " + ("unknown" if cost is None else f"USD {cost:.4f}")
                 + ("" if run.get("cost_complete", True) else " (incomplete)"))
    return ", ".join(parts)


def run_time_text(execution):
    """Run time and the API latency within it, measured over the same span (R-018)."""
    runtime = execution.get("runtime_seconds")
    if runtime is None:
        return "not recorded"
    return f"{runtime:.2f} s, of which API latency {execution.get('api_latency_seconds') or 0.0:.2f} s"


def verification_time_text(execution, verification_seconds):
    """The verifier's time, after the run, with the share its Crossref requests took (R-018)."""
    if verification_seconds is None:
        return "not recorded"
    crossref = ((execution.get("usage_summary") or {}).get("components") or {}).get("crossref") or {}
    if not crossref.get("calls"):
        return f"{verification_seconds:.2f} s, no Crossref requests"
    return (f"{verification_seconds:.2f} s, of which Crossref {crossref['latency_seconds']:.2f} s "
            f"({crossref['calls']} request(s))")


def footer(state, limits, verification_seconds=None):
    execution = state.get("execution") or {}
    models = sorted({r.get("model") for r in execution.get("usage_ledger", []) if r.get("model")})
    return {"Model": ", ".join(models) or "none called", "Limits": limits,
            "Used": resources_used(execution), "Run time": run_time_text(execution),
            "Verification time": verification_time_text(execution, verification_seconds),
            "Date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
            "Code version": code_version()}


def finalise_report(system, state, draft, rerender, run_dir, *, lookups=True, extra_failures=(),
                    limits="", client=None):
    """Verify `draft` and write the four artefacts; return (verification, final_md, files).

    rerender() renders the report again from the state; it is called before any
    Crossref lookup, so the comparison is with the state the draft came from.
    """
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "report_draft.md").write_text(draft, encoding="utf-8")
    inputs = adaptive_inputs(state) if system == "adaptive" else baseline_inputs(state)
    started = perf_counter()
    try:
        # Re-render before anything touches the state: creating the usage
        # tracker below rewrites the usage summary the report shows.
        rerendered = rerender()
        if lookups and client is None:
            tracker = APIUsageTracker(state.setdefault("execution", {}), UsageLimits())
            client = crossref_client(tracker)
        verification = verify(inputs, draft, rerendered, client=client if lookups else None,
                              extra_failures=extra_failures)
    except Exception as error:  # A verifier bug must not cost the run its report (ADR-004).
        verification = failed_verification(system, error)
    verification["elapsed_seconds"] = round(perf_counter() - started, 3)
    if lookups and client is not None:
        _save_responses(run_dir, client)
    final_md = draft + verification_section(verification)
    view = (adaptive_view if system == "adaptive" else baseline_view)(
        state, verification, inputs, footer(state, limits, verification["elapsed_seconds"]))
    paths = {"run_dir": run_dir, "report_draft_md": run_dir / "report_draft.md",
             "verification_json": run_dir / "verification.json",
             "report_md": run_dir / "report.md", "report_html": run_dir / "report.html"}
    _write_json(paths["verification_json"], verification)
    paths["report_md"].write_text(final_md, encoding="utf-8")
    paths["report_html"].write_text(render_html(view), encoding="utf-8")
    files = {name: str(path.resolve()) for name, path in paths.items()}
    files["report_html_uri"] = paths["report_html"].resolve().as_uri()
    return verification, final_md, files


def _save_responses(run_dir, client):
    """Copy the Crossref responses this run used, so its results can be reproduced."""
    used = [entry for entry in client.used.values() if entry.get("result") in ("found", "not_found")]
    if not used:
        return
    folder = run_dir / "crossref"
    folder.mkdir(exist_ok=True)
    for entry in used:
        name = entry["doi"].replace("/", "_").replace(":", "_")[:120] + ".json"
        _write_json(folder / name, {k: entry.get(k) for k in
                                    ("doi", "result", "http_status", "source", "pool", "retrieved_at", "message")})
