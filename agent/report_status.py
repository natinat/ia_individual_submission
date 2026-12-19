"""Plain-language sentences for run and assessment statuses, for the HTML report.

Each sentence is built from the saved state only. The raw status stays beside
it in the report, so the sentence can always be traced to the value it reads.
"""


def _of(execution):
    done, limit = execution.get("iteration", 0), execution.get("max_iterations")
    return f"{done} of {limit}" if limit else f"{done}"


def _iterations(execution):
    count = _of(execution)
    return f"{count} iteration" + ("" if count == "1" else "s")


def adaptive_status_sentence(state):
    execution = state.get("execution") or {}
    status = execution.get("status")
    after = f"after {_iterations(execution)}"
    limit = execution.get("max_iterations")
    if status == "coverage_met":
        return f"Stopped: coverage target met {after}"
    if status == "evidence_sufficient":
        return f"Stopped: evidence judged sufficient {after}"
    if status == "operational_limit_reached":
        # The iteration count tells which limit stopped the run: reaching the
        # iteration limit, or an API-call or token limit before it.
        if limit and execution.get("iteration", 0) >= limit:
            return f"Stopped: iteration limit reached ({_of(execution)}) before the coverage target was met"
        return f"Stopped: the API-call or token limit was reached {after}, before the coverage target was met"
    if status == "stopped_for_assessment_reserve":
        return f"Stopped: searching ended {after} to keep enough budget for the final assessment"
    if status == "no_new_queries":
        return f"Stopped: the planner proposed no new searches {after}"
    if status == "failed":
        return f"The run failed {after}; the report may be incomplete"
    return "The run did not finish"


def baseline_status_sentence(state):
    execution = state.get("execution") or {}
    status = execution.get("status")
    queries = state.get("queries") or []
    run = sum(1 for record in state.get("search_history") or [] if record.get("status") == "completed")
    if status == "completed":
        return f"Completed: {run} of {len(queries)} fixed queries run, and the selected publications synthesised"
    if status == "no_evidence":
        return f"Completed without evidence: {run} of {len(queries)} fixed queries returned no usable publications"
    if status == "retrieval_limit_reached":
        return f"Stopped: the API-call limit ended retrieval after {run} of {len(queries)} fixed queries"
    if status == "request_limit_reached":
        return "Stopped: the API-call limit left no request for the synthesis"
    if status == "token_preflight_limit_reached":
        return "Stopped: the synthesis request would not fit in the token limit, so it was not sent"
    if status == "token_limit_exceeded":
        return "Completed, but the synthesis call took the run over its token limit"
    if status == "interrupted":
        return "The run was interrupted"
    if status == "failed":
        stage = (state.get("failure") or {}).get("stage")
        return "The run failed" + (f" during {stage}" if stage else "") + "; the report may be incomplete"
    return "The run did not finish"


def adaptive_assessment_sentence(state):
    results = state.get("assessment_results") or {}
    status = results.get("assessment_status")
    if status == "completed":
        return "The final assessment was completed"
    if status == "no_evidence":
        return "No final assessment: no screened-relevant publications were available"
    if status == "skipped_budget":
        return "No final assessment: the remaining budget was too small for it"
    if status == "failed":
        reason = results.get("failure_reason")
        return "The final assessment failed" + (f" ({reason})" if reason else "")
    return "The final assessment was not run"


def baseline_assessment_sentence(state):
    if state.get("synthesis"):
        return "The final synthesis was completed"
    failure = state.get("failure") or {}
    if failure.get("stage") == "synthesis":
        return "The final synthesis failed" + (f" ({failure['reason']})" if failure.get("reason") else "")
    return "The final synthesis was not run"


def baseline_assessment_status(state):
    """The baseline has no assessment status field; this is the value shown as raw."""
    if state.get("synthesis"):
        return "completed"
    return "failed" if (state.get("failure") or {}).get("stage") == "synthesis" else "not_run"
