"""Command-line entry point for the preliminary academic literature agent.

Run from the project root: python -m agent.main
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from time import perf_counter

from agent.api_usage import (DEFAULT_LIMITS, FINAL_CALL_MAX_OUTPUT_TOKENS, APIUsageTracker, UsageLimits,
                             cost_line, estimate_check_line)
from agent.controller import ResearchController
from agent.input_parser import ResearchInput, parse_research_input
from agent.shared_state import ResearchState
from agent.report_write import write_report
from agent.report_finalise import finalise_report, run_time_text, verification_time_text
from agent.baseline_report import save_adaptive_human_review
from agent.progress import Progress


def verification_line(verification) -> str:
    """The verifier's outcome in one line, for the console and the run log."""
    bib = verification.get("metrics", {}).get("bibliography", {})
    return (f"Verification: {verification.get('verification_status')}; integrity "
            f"{'passed' if verification.get('integrity_passed') else 'not passed'}; "
            f"references verified {bib.get('verified', 0)} of {bib.get('references', 0)}")


def _save_failed_run(state: dict, reports_dir: Path, stage: str, error: Exception) -> Path:
    """Save raw partial state even when final schema validation fails."""
    snapshot = dict(state)
    snapshot["execution"] = {**state.get("execution", {}), "status": "failed"}
    # Keep error metadata small; API exception messages may contain request data.
    payload = {"state": snapshot, "failure": {"stage": stage, "type": type(error).__name__}}
    reports_dir.mkdir(parents=True, exist_ok=True)
    stem = f"failed_research_state_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    path = reports_dir / f"{stem}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(snapshot, output_path=reports_dir / f"{stem}.txt")
    return path


def _limits_text(args) -> str:
    return (f"iterations {args.max_iterations}, API calls {args.max_api_calls}, tokens {args.max_tokens}, "
            f"output tokens {args.max_output_tokens}, results per query {args.max_results_per_query}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a preliminary academic literature search.")
    parser.add_argument("--question", help="Research request, including optional publication filters.")
    # Defaults come from the single source in agent/api_usage.py (R-009).
    parser.add_argument("--max-iterations", type=int, default=DEFAULT_LIMITS.max_iterations)
    parser.add_argument("--max-api-calls", type=int, default=DEFAULT_LIMITS.max_api_calls)
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_LIMITS.max_tokens)
    parser.add_argument("--max-results-per-query", type=int, default=DEFAULT_LIMITS.max_results_per_query)
    # Output cap for the final assessment; one value shared with the baseline synthesis (ADR-002).
    parser.add_argument("--max-output-tokens", type=int, default=FINAL_CALL_MAX_OUTPUT_TOKENS)
    parser.add_argument("--structured-input", action="store_true",
                        help="Use the exact question and explicit filters without the LLM input parser.")
    parser.add_argument("--min-citations", type=int, default=None)
    parser.add_argument("--year-from", type=int)
    parser.add_argument("--year-to", type=int)
    parser.add_argument("--reports-dir", type=Path, default=None)
    parser.add_argument("--quiet", action="store_true",
                        help="Do not print the progress lines; run_log.txt is still written.")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    for name in ("max_iterations", "max_api_calls", "max_tokens", "max_results_per_query", "max_output_tokens"):
        if getattr(args, name) < 1:
            raise ValueError(f"--{name.replace('_', '-')} must be at least 1")
    if not args.structured_input and any(
        value is not None for value in (args.min_citations, args.year_from, args.year_to)
    ):
        raise ValueError("Explicit filter flags require --structured-input.")

    print("Welcome to the Academic Research Agent!")
    user_request = args.question if args.question is not None else input(
        "Please share your research question.\n"
        "Optionally, you can specify a minimum number of citations "
        "and a publication year range:\n> "
    )
    if not user_request.strip():
        raise ValueError("Please provide a research question.")

    started = perf_counter()
    progress = Progress(quiet=args.quiet)
    project_root = Path(__file__).resolve().parent.parent
    reports_dir = args.reports_dir or project_root / "reports"
    state = ResearchState(research_question=user_request.strip()).model_dump()
    stage = "input_parser"
    try:
        if args.structured_input:
            parsed = ResearchInput(
                research_question=user_request.strip(),
                min_citations=args.min_citations if args.min_citations is not None else 0,
                year_from=args.year_from,
                year_to=args.year_to,
            )
        else:
            # The parser's call is recorded (unbudgeted) in the same ledger as
            # the controller's calls, so a run's total cost stays complete (R-011).
            parsed = parse_research_input(
                user_request.strip(), tracker=APIUsageTracker(state["execution"], UsageLimits()))
        state["research_question"] = parsed.research_question
        print("\nInterpreted research request:")
        print(parsed.model_dump_json(indent=2))

        stage = "controller"
        controller = ResearchController(
            max_iterations=args.max_iterations,
            max_api_calls=args.max_api_calls,
            max_tokens=args.max_tokens,
            max_results_per_query=args.max_results_per_query,
            final_max_output_tokens=args.max_output_tokens,
            progress=progress,
        )
        result = controller.run(
            research_question=parsed.research_question,
            state=state,
            min_citations=parsed.min_citations,
            year_from=parsed.year_from,
            year_to=parsed.year_to,
        )
        state = result
        state.setdefault("execution", {})["runtime_seconds"] = round(perf_counter() - started, 2)
        stage = "final_state_validation"
        ResearchState.model_validate(result)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        # One folder per run, inside --reports-dir (ADR-004).
        run_dir = reports_dir / f"run_{timestamp}"
        stage = "verification"
        if state.get("draft_report"):
            # Verified on the raw state the controller rendered from: validation
            # drops fields the writer reads, which would change a re-render.
            verification, final_report, files = finalise_report(
                "adaptive", state, state["draft_report"], lambda: write_report(state), run_dir,
                limits=_limits_text(args))
            state.update(verification_results=verification, final_report=final_report, report_files=files)
            progress(verification_line(verification))
            progress(f"Report: {files['report_html']}")
        validated = ResearchState.model_validate(state)
        stage = "human_review_export"
        run_dir.mkdir(parents=True, exist_ok=True)
        review_path = run_dir / "human_review.csv"
        review_items = save_adaptive_human_review(validated.model_dump(), review_path)
        validated.human_review_path = str(review_path.resolve())
    except Exception as error:
        state.setdefault("execution", {})["runtime_seconds"] = round(perf_counter() - started, 2)
        try:
            path = _save_failed_run(state, reports_dir, stage, error)
            progress(f"Failed at {stage} ({type(error).__name__}); partial run saved to: {path.resolve()}")
            progress.write(reports_dir, f"{path.stem}_run_log.txt")
            print(f"Partial run saved to: {path.resolve()}", file=sys.stderr)
        except Exception as save_error:
            print(f"Could not fully save partial run ({type(save_error).__name__}).", file=sys.stderr)
        raise
    state_path = run_dir / "research_state.json"
    state_path.write_text(validated.model_dump_json(indent=2), encoding="utf-8")
    progress.write(run_dir)

    execution = validated.execution
    print("\nExecution summary")
    print(f"Status: {execution.status}")
    print(f"Iterations: {execution.iteration}/{args.max_iterations}")
    print(f"API calls: {execution.api_calls}/{args.max_api_calls}")
    print(f"Tokens used: {execution.tokens_used}/{args.max_tokens}")
    print(f"Run time: {run_time_text(execution.model_dump())}")
    if validated.verification_results:
        print("Verification time: " + verification_time_text(
            execution.model_dump(), validated.verification_results.get("elapsed_seconds")))
    print(cost_line(execution.usage_summary))
    print(estimate_check_line(execution.usage_summary))
    reserve = validated.budget_reserve
    if reserve.reserve_enabled is False:
        print("Assessment reserve: not kept (budget below the start-up minimum)")
    elif reserve.reserve_enabled:
        print("Assessment reserve: kept" + ("; it stopped further searching" if reserve.stopped_retrieval else ""))
    print(f"Publications: {len(validated.publications)}")
    print(f"Unresolved subquestions: {', '.join(execution.unresolved_subquestion_ids) or 'None'}")
    print(f"State JSON: {state_path.resolve()}")
    print(f"Human review CSV: {review_path.resolve()} ({review_items} items)")
    verification = validated.verification_results
    if validated.report_files.get("report_html_uri"):
        print(f"Report: {validated.report_files['report_html_uri']}")
    if verification:
        print(verification_line(verification))
        # The exit code depends on integrity only (ADR-004).
        if not verification.get("integrity_passed"):
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
