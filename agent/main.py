"""Command-line entry point for the preliminary academic literature agent.

Run from the project root: python -m agent.main
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from agent.controller import ResearchController
from agent.input_parser import parse_research_input
from agent.shared_state import ResearchState
from agent.report_write import write_report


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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a preliminary academic literature search.")
    parser.add_argument("--question", help="Research request, including optional publication filters.")
    parser.add_argument("--max-iterations", type=int, default=2)
    parser.add_argument("--max-api-calls", type=int, default=20)
    parser.add_argument("--max-tokens", type=int, default=15000)
    parser.add_argument("--max-results-per-query", type=int, default=3)
    parser.add_argument("--reports-dir", type=Path, default=None)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    for name in ("max_iterations", "max_api_calls", "max_tokens", "max_results_per_query"):
        if getattr(args, name) < 1:
            raise ValueError(f"--{name.replace('_', '-')} must be at least 1")

    print("Welcome to the Academic Research Agent!")
    user_request = args.question if args.question is not None else input(
        "Please share your research question.\n"
        "Optionally, you can specify a minimum number of citations "
        "and a publication year range:\n> "
    )
    if not user_request.strip():
        raise ValueError("Please provide a research question.")

    parsed = parse_research_input(user_request.strip())
    print("\nInterpreted research request:")
    print(parsed.model_dump_json(indent=2))

    controller = ResearchController(
        max_iterations=args.max_iterations,
        max_api_calls=args.max_api_calls,
        max_tokens=args.max_tokens,
        max_results_per_query=args.max_results_per_query,
    )
    project_root = Path(__file__).resolve().parent.parent
    reports_dir = args.reports_dir or project_root / "reports"
    state = ResearchState(research_question=parsed.research_question).model_dump()
    stage = "controller"
    try:
        result = controller.run(
            research_question=parsed.research_question,
            state=state,
            min_citations=parsed.min_citations,
            year_from=parsed.year_from,
            year_to=parsed.year_to,
        )
        state = result
        stage = "final_state_validation"
        validated = ResearchState.model_validate(result)
    except Exception as error:
        try:
            path = _save_failed_run(state, reports_dir, stage, error)
            print(f"Partial run saved to: {path.resolve()}", file=sys.stderr)
        except Exception as save_error:
            print(f"Could not fully save partial run ({type(save_error).__name__}).", file=sys.stderr)
        raise
    reports_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    state_path = reports_dir / f"research_state_{timestamp}.json"
    state_path.write_text(validated.model_dump_json(indent=2), encoding="utf-8")

    execution = validated.execution
    print("\nExecution summary")
    print(f"Status: {execution.status}")
    print(f"Iterations: {execution.iteration}/{args.max_iterations}")
    print(f"API calls: {execution.api_calls}/{args.max_api_calls}")
    print(f"Tokens used: {execution.tokens_used}/{args.max_tokens}")
    print(f"Publications: {len(validated.publications)}")
    print(f"Unresolved subquestions: {', '.join(execution.unresolved_subquestion_ids) or 'None'}")
    print(f"State JSON: {state_path.resolve()}")
    print("Literature report: saved by the Controller in the reports directory")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
