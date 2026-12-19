"""Assessment budget reserve (R-001, ADR-002): estimator, guards, statuses, reporting."""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import openai
import pytest

from agent import baseline, controller as controller_module, main as adaptive_main
from agent.api_usage import (FINAL_CALL_MAX_OUTPUT_TOKENS, APIUsageTracker, UsageLimits,
                             estimate_tokens)
from agent.baseline_report import BaselineSynthesis
from agent.controller import ResearchController
from agent.shared_state import ResearchState
from evaluation import run_comparison
from tests.test_baseline import services  # noqa: F401  (pytest fixture)
from tests.test_budget_reserve_scenario import MAX_TOKENS, OPTIONS, run_scenario
from tests.test_end_to_end import invoke, service  # noqa: F401  (pytest fixture)

LLM_COMPONENTS = {'planner_initial', 'planner_requery', 'screening', 'assessment'}
SUBQUESTIONS = [{'id': f'subq{i}', 'question': f'Aspect {i} of the question?'} for i in range(1, 4)]


def scenario(tmp_path, **kwargs):
    capture = {}
    summary = run_scenario(tmp_path, capture=capture, **kwargs)
    return summary, capture['state'], capture['requests']


def saved_state(service_):
    return ResearchState.model_validate_json(next(service_['reports'].glob('run_*/research_state.json')).read_text())


# --- Estimator ---------------------------------------------------------------

def test_estimates_are_conservative_against_mocked_usage(tmp_path):
    _, state, _ = scenario(tmp_path)
    records = [r for r in state.execution.usage_ledger if r.component in LLM_COMPONENTS]
    assert {r.component for r in records} == LLM_COMPONENTS
    for record in records:
        assert record.estimated_tokens is not None, record.component
        assert record.estimated_tokens >= record.total_tokens, record
    # The per-component estimate check (the trial-run check) agrees.
    for name in LLM_COMPONENTS:
        check = state.execution.usage_summary['components'][name]['estimate_check']
        assert check['calls'] > 0 and check['exceeded_calls'] == 0, name
        assert check['max_actual_to_estimate'] <= 1
    calls = sum(1 for r in records)
    assert f'actual tokens exceeded the estimate in 0 of {calls} calls' in state.draft_report
    # The final assessment estimate is recorded next to the actual usage.
    budget = state.budget_reserve
    assert budget.assessment_estimate_tokens >= budget.assessment_actual_tokens > 0
    assert budget.assessment_usage_estimated is False


def test_estimate_grows_with_the_evidence():
    sizes = [1000, 5000, 20000]
    raw = [estimate_tokens(size, 2000) for size in sizes]
    calibrated = [estimate_tokens(size, 2000, ratio=0.25) for size in sizes]
    assert raw == sorted(raw) and len(set(raw)) == 3
    assert calibrated == sorted(calibrated) and len(set(calibrated)) == 3
    # Calibration lowers the bound but never below the full output allowance.
    assert all(2000 < c < r for c, r in zip(calibrated, raw))

    controller = ResearchController()
    state = ResearchState(research_question='Q?').model_dump()
    state['plan'] = {'subquestions': SUBQUESTIONS}
    controller.tracker = APIUsageTracker(state['execution'], UsageLimits())
    estimates = [controller._assessment_estimate(state, controller._placeholders(n, 1500, ['subq1']))
                 for n in (1, 5, 10)]
    assert estimates == sorted(estimates) and len(set(estimates)) == 3


# --- Guards before retrieval -------------------------------------------------

def retrieval_setup(monkeypatch, extra_calls, extra_tokens):
    """A controller whose budget is exactly the reserve need plus the given margins."""
    search = Mock(return_value=[])
    monkeypatch.setattr(controller_module, 'search_openalex', search)
    controller = ResearchController(max_results_per_query=3)
    controller.min_citations = controller.year_from = controller.year_to = None
    state = ResearchState(research_question='Q?').model_dump()
    state['plan'] = {'subquestions': SUBQUESTIONS}
    state['pending_search_queries'] = [{'query': 'one query', 'subquestion_id': 'subq1',
                                        'subquestion_ids': ['subq1']}]
    state['budget_reserve']['reserve_enabled'] = True
    controller.tracker = APIUsageTracker(state['execution'], UsageLimits())
    calls, tokens = controller._reserve_need(state, 3)
    controller.tracker = APIUsageTracker(state['execution'], UsageLimits(
        max_api_calls=calls + 1 + extra_calls, max_tokens=tokens + extra_tokens))
    return controller, state, search, tokens


def test_retrieval_does_not_start_when_its_screening_is_unaffordable(monkeypatch):
    controller, state, search, need = retrieval_setup(monkeypatch, extra_calls=5, extra_tokens=-1)
    # The assessment of the evidence held so far (none) would still fit; only
    # screening the new results would not.
    assert controller._assessment_estimate(state, []) < controller.tracker.remaining_tokens()
    controller.retrieve_publications(state)
    search.assert_not_called()
    assert state['pending_search_queries'], 'the query stays queued, not consumed'
    assert state['budget_reserve']['stopped_retrieval'] is True
    check = state['budget_reserve']['checks'][-1]
    assert (check['step'], check['allowed'], check['needed_tokens']) == ('retrieval', False, need)


def test_retrieval_starts_when_the_budget_just_fits(monkeypatch):
    controller, state, search, _ = retrieval_setup(monkeypatch, extra_calls=5, extra_tokens=0)
    controller.retrieve_publications(state)
    search.assert_called_once()
    assert state['budget_reserve']['stopped_retrieval'] is False


@pytest.mark.parametrize('spare_calls,max_retries', [(0, 0), (1, 1), (2, 2), (6, 2)])
def test_retries_use_only_spare_calls(monkeypatch, spare_calls, max_retries):
    controller, state, search, _ = retrieval_setup(monkeypatch, extra_calls=spare_calls, extra_tokens=0)
    controller.retrieve_publications(state)
    assert search.call_args.kwargs['max_retries'] == max_retries


# --- Statuses ----------------------------------------------------------------

# Outcomes of the unchanged code (a90531c) for these offline scenarios, taken by
# running them there before this change: the reserve must not alter any of them.
BEFORE = [
    ('coverage', [], 'coverage_met', 'completed', 3, 6, 7),
    ('requery', ['--max-iterations', '2'], 'coverage_met', 'completed', 4, 6, 10),
    ('undercovered', ['--max-iterations', '1'], 'operational_limit_reached', 'completed', 3, 5, 7),
    ('no_results', ['--max-iterations', '2'], 'operational_limit_reached', 'no_evidence', 6, 0, 8),
]


@pytest.mark.parametrize('scenario_name,options,status,assessment,searches,publications,calls', BEFORE)
def test_generous_budget_gives_the_same_outcome_as_before(service, scenario_name, options, status,
                                                         assessment, searches, publications, calls):
    service['scenario'] = scenario_name
    assert invoke(service, *options) == 0
    state = saved_state(service)
    assert (state.execution.status, state.assessment_results.get('assessment_status'),
            len(state.search_history), len(state.publications), state.execution.api_calls) == (
        status, assessment, searches, publications, calls)
    budget = state.budget_reserve
    assert budget.reserve_enabled is True and budget.stopped_retrieval is False
    assert budget.warnings == []
    assert budget.checks and all(check['allowed'] for check in budget.checks)


@pytest.mark.parametrize('options', [['--max-api-calls', '1'], ['--max-api-calls', '2'], ['--max-tokens', '1']])
def test_budget_below_any_reserve_runs_as_before_with_a_warning(service, options):
    # These budgets run out before any screening, so the outcome is the same as
    # on the unchanged code (a90531c): no_evidence, no assessment call. What is
    # new is the warning that no reserve could be kept.
    assert invoke(service, *options) == 0
    state = saved_state(service)
    assert state.execution.status == 'operational_limit_reached'
    assert state.assessment_results['assessment_status'] == 'no_evidence'
    assert 'BaselineSynthesis' not in service['calls']
    assert state.budget_reserve.reserve_enabled is False
    [warning] = state.budget_reserve.warnings
    assert 'below the estimated minimum' in warning and 'may be skipped' in warning
    assert f'**Budget warning:** {warning}' in state.draft_report


def test_budget_below_any_reserve_reports_skipped_budget_honestly(tmp_path):
    # Below the start-up estimate but enough to screen evidence: the run goes
    # on without a reserve, as before, and the assessment is skipped and says why.
    options = ['--max-iterations', '12', '--max-api-calls', '200', '--max-tokens', '20000',
               '--max-results-per-query', '5']
    summary, state, requests = scenario(tmp_path, options=options)
    budget = state.budget_reserve
    assert budget.reserve_enabled is False and budget.startup_estimate_tokens > 20000
    assert summary['relevant_publications'] > 0
    assert summary['assessment_status'] == 'skipped_budget'
    assert not assessment_requests(requests)
    assert 'no reserve was kept' in state.assessment_results['justification']
    [warning] = budget.warnings
    assert '20000 tokens' in warning and 'may be skipped' in warning
    assert f'**Budget warning:** {warning}' in state.draft_report
    assert 'skipped_budget' in state.draft_report


def test_reserve_stop_renders_in_the_report(tmp_path):
    summary, state, _ = scenario(tmp_path)
    assert summary['execution_status'] == 'stopped_for_assessment_reserve'
    assert summary['tokens_used'] <= MAX_TOKENS
    report = state.draft_report
    assert 'stopped_for_assessment_reserve' in report
    assert 'Searching stopped early to keep enough budget for the final assessment' in report
    assert 'This check stopped further searching.' in report
    assert (f'**Final assessment budget:** estimated {state.budget_reserve.assessment_estimate_tokens} '
            f'tokens; {state.budget_reserve.assessment_actual_tokens} tokens used.') in report
    assert 'not provider or account spending caps' in report


# --- Final assessment call ---------------------------------------------------

def assessment_requests(requests):
    return [r for r in requests if r['text']['format']['name'] == 'BaselineSynthesis']


@pytest.mark.parametrize('options,expected', [([], FINAL_CALL_MAX_OUTPUT_TOKENS),
                                              (['--max-output-tokens', '3000'], 3000)])
def test_assessment_receives_max_output_tokens(tmp_path, options, expected):
    _, state, requests = scenario(tmp_path, options=[*OPTIONS, *options])
    [request] = assessment_requests(requests)
    assert request['max_output_tokens'] == expected
    assert state.budget_reserve.final_max_output_tokens == expected


def test_incomplete_assessment_response_is_recorded_as_failed(tmp_path):
    summary, state, _ = scenario(tmp_path, assessment='incomplete')
    assert summary['exit_code'] == 0
    results = state.assessment_results
    assert results['assessment_status'] == 'failed'
    assert results['failure_type'] == 'IncompleteResponseError'
    assert results['failure_reason'] == "response status 'incomplete' (max_output_tokens)"
    assert 'claims' not in results, 'a partial assessment is never used'
    [record] = [r for r in state.execution.usage_ledger if r.component == 'assessment']
    # The response arrived, so its reported usage is recorded, not the estimate.
    assert record.usage_estimated is False and record.total_tokens > 0
    assert 'incomplete or invalid' in state.draft_report


def test_other_assessment_errors_still_propagate(tmp_path):
    # Only an incomplete or unparseable response is a handled failure (ADR-002,
    # decision 6). An API error is recorded as failed and then raised, so a
    # service fault is never reported as a completed run.
    with pytest.raises(openai.InternalServerError):
        run_scenario(tmp_path, assessment='server_error')
    snapshot = json.loads(next((tmp_path / 'reports').glob('failed_research_state_*.json')).read_text())
    results = snapshot['state']['assessment_results']
    assert results['assessment_status'] == 'failed'
    assert results['failure_type'] == 'InternalServerError'
    assert snapshot['state']['execution']['status'] == 'failed'
    [record] = [r for r in snapshot['state']['execution']['usage_ledger'] if r['component'] == 'assessment']
    assert record['status'] == 'InternalServerError' and record['usage_estimated'] is True


def test_truncated_assessment_response_is_recorded_as_failed_with_estimated_usage(tmp_path):
    summary, state, _ = scenario(tmp_path, assessment='truncated')
    assert summary['exit_code'] == 0
    results = state.assessment_results
    assert results['assessment_status'] == 'failed'
    assert 'could not be parsed' in results['failure_reason']
    [record] = [r for r in state.execution.usage_ledger if r.component == 'assessment']
    # The SDK raised before returning usage, so the estimate stands in for it.
    assert record.status == 'ValidationError'
    assert record.usage_estimated is True and record.total_tokens == record.estimated_tokens
    assert state.budget_reserve.assessment_usage_estimated is True
    assert 'estimated; usage was not reported' in state.draft_report


# --- Baseline ----------------------------------------------------------------

def run_baseline(tmp_path, name, **config):
    return baseline.run_baseline('Sleep?', tmp_path / name, queries=['first query'],
                                 config=baseline.BaselineConfig(**config))


def test_baseline_sends_the_full_shared_output_allowance(tmp_path, services):
    _, _, client = services
    state = run_baseline(tmp_path, 'full')
    assert state['execution']['status'] == 'completed'
    assert client.responses.parse.call_args.kwargs['max_output_tokens'] == FINAL_CALL_MAX_OUTPUT_TOKENS
    [record] = [r for r in state['execution']['usage_ledger'] if r['component'] == 'baseline_synthesis']
    # No LLM call precedes synthesis, so the estimate is the raw byte bound.
    assert record['estimated_tokens'] == state['execution']['estimated_synthesis_tokens']
    assert record['estimated_tokens'] == estimate_tokens(record['request_bytes'], FINAL_CALL_MAX_OUTPUT_TOKENS)


def test_baseline_skips_synthesis_rather_than_shrinking_the_output_limit(tmp_path, services):
    _, _, client = services
    needed = run_baseline(tmp_path, 'probe')['execution']['estimated_synthesis_tokens']
    client.responses.parse.reset_mock()
    state = run_baseline(tmp_path, 'short', max_tokens=needed - 1)
    client.responses.parse.assert_not_called()
    assert state['execution']['status'] == 'token_preflight_limit_reached'
    assert f'up to {needed} tokens' in state['execution']['status_reason']
    assert f'full {FINAL_CALL_MAX_OUTPUT_TOKENS}-token output allowance' in state['execution']['status_reason']
    assert state['synthesis'] is None
    # Exactly enough: the call goes ahead with the full allowance.
    state = run_baseline(tmp_path, 'exact', max_tokens=needed)
    assert client.responses.parse.call_args.kwargs['max_output_tokens'] == FINAL_CALL_MAX_OUTPUT_TOKENS


def test_baseline_incomplete_synthesis_is_a_failure_with_reason(tmp_path, services):
    _, _, client = services
    complete = client.responses.parse.side_effect

    def incomplete(**kwargs):
        response = complete(**kwargs)
        return SimpleNamespace(**{**vars(response), 'status': 'incomplete',
                                  'incomplete_details': SimpleNamespace(reason='max_output_tokens')})

    client.responses.parse.side_effect = incomplete
    state = run_baseline(tmp_path, 'incomplete')
    assert state['execution']['status'] == 'failed'
    assert state['failure'] == {'stage': 'synthesis', 'type': 'IncompleteResponseError',
                                'reason': "response status 'incomplete' (max_output_tokens)"}
    assert state['synthesis'] is None


def test_baseline_truncated_synthesis_is_a_failure_with_reason(tmp_path, services):
    _, _, client = services
    try:
        BaselineSynthesis.model_validate_json('{"claims": [')
    except Exception as error:
        truncated = error
    client.responses.parse.side_effect = truncated
    state = run_baseline(tmp_path, 'truncated')
    assert state['execution']['status'] == 'failed'
    assert state['failure']['type'] == 'IncompleteResponseError'
    assert 'could not be parsed' in state['failure']['reason']
    [record] = [r for r in state['execution']['usage_ledger'] if r['component'] == 'baseline_synthesis']
    assert record['usage_estimated'] is True


# --- Shared output allowance -------------------------------------------------

def test_every_entry_point_shares_the_final_output_allowance():
    assert ResearchController().final_max_output_tokens == FINAL_CALL_MAX_OUTPUT_TOKENS
    assert adaptive_main.build_parser().parse_args([]).max_output_tokens == FINAL_CALL_MAX_OUTPUT_TOKENS
    assert baseline.BaselineConfig().max_output_tokens == FINAL_CALL_MAX_OUTPUT_TOKENS
    comparison = run_comparison.build_parser().parse_args(['--question', 'Q?', '--output-dir', 'unused'])
    assert comparison.max_output_tokens == FINAL_CALL_MAX_OUTPUT_TOKENS
