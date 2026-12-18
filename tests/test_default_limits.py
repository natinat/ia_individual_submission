"""One source of truth for default limits across entry points (R-009)."""
from agent import main as adaptive_main
from agent.api_usage import DEFAULT_LIMITS, UsageLimits
from agent.baseline import BaselineConfig
from agent.controller import ResearchController
from evaluation import run_comparison

AGREED = {'max_iterations': 3, 'max_api_calls': 40, 'max_tokens': 100_000, 'max_results_per_query': 3}


def test_single_source_has_the_agreed_values():
    assert {name: getattr(DEFAULT_LIMITS, name) for name in AGREED} == AGREED
    assert UsageLimits() == DEFAULT_LIMITS


def test_every_entry_point_uses_the_shared_defaults():
    controller = ResearchController()
    adaptive = adaptive_main.build_parser().parse_args([])
    comparison = run_comparison.build_parser().parse_args(['--question', 'Q?', '--output-dir', 'unused'])
    for name, value in AGREED.items():
        assert getattr(controller, name) == value, name
        assert getattr(adaptive, name) == value, name
        assert getattr(comparison, name) == value, name
    # The baseline has no iterations; its call and token allowances match.
    baseline = BaselineConfig()
    assert (baseline.max_api_calls, baseline.max_tokens) == (AGREED['max_api_calls'], AGREED['max_tokens'])
