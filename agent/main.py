"""Command-line entry point for the preliminary academic literature agent.

Run from the project root: python -m agent.main
"""

import argparse
from datetime import datetime
from pathlib import Path

from agent.controller import ResearchController
from agent.input_parser import parse_research_input
from agent.shared_state import ResearchState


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
    user_request = args.question if args.question is not None else input("Research question (optional filters allowed): > ")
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
    result = controller.run(
        research_question=parsed.research_question,
        state=ResearchState(research_question=parsed.research_question).model_dump(),
        min_citations=parsed.min_citations,
        year_from=parsed.year_from,
        year_to=parsed.year_to,
    )
    validated = ResearchState.model_validate(result)
    project_root = Path(__file__).resolve().parent.parent
    reports_dir = args.reports_dir or project_root / "reports"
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
