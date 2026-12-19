"""Per-call usage ledger shared by the adaptive agent and the baseline (R-012)."""
import itertools
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from agent import api_usage, input_parser
from agent import openalex_retrieval as retrieval
from agent.api_usage import (APIUsageTracker, UsageLimits, call_llm, estimate_check_line, record_tokens,
                             summarise_ledger, usage_report_lines)
from tests.test_budget_reserve_scenario import run_scenario

LLM_COMPONENTS = ('planner_initial', 'planner_requery', 'screening', 'assessment', 'baseline_synthesis')


def tracker(**limits):
    return APIUsageTracker({'api_calls': 0, 'tokens_used': 0}, UsageLimits(**limits))


def responses_usage(input_tokens=100, output_tokens=20, cached=None, reasoning=None):
    """Responses-API usage; detail objects are left out when not supplied."""
    usage = SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens,
                            total_tokens=input_tokens + output_tokens)
    if cached is not None:
        usage.input_tokens_details = SimpleNamespace(cached_tokens=cached)
    if reasoning is not None:
        usage.output_tokens_details = SimpleNamespace(reasoning_tokens=reasoning)
    return usage


def fake_create(usage, status='completed'):
    return lambda **kwargs: SimpleNamespace(output_parsed=object(), status=status, usage=usage)


def openalex_reply(status=200):
    reply = Mock()
    reply.status_code = status
    reply.raise_for_status.side_effect = Exception(f'HTTP {status}') if status >= 400 else None
    reply.json.return_value = {'results': [{
        'id': 'https://openalex.org/W1', 'title': 'Paper', 'abstract_inverted_index': {'hello': [0]},
        'authorships': [], 'publication_year': 2024}]}
    return reply


def test_every_component_is_recorded_with_its_usage(monkeypatch):
    t = tracker(max_api_calls=50, max_tokens=10**6)
    t.iteration = 2
    for number, component in enumerate(LLM_COMPONENTS, 1):
        call_llm(t, component, fake_create(responses_usage(100 * number, 10, cached=5, reasoning=0)),
                 model='gpt-6-luna', input=[{'role': 'user', 'content': 'x' * number}])
    monkeypatch.setattr(retrieval.requests, 'get', lambda *a, **k: openalex_reply())
    retrieval.retrieve_publications('query', tracker=t, retry_delay=0)
    chat_usage = SimpleNamespace(prompt_tokens=30, completion_tokens=7, total_tokens=37,
                                 prompt_tokens_details=SimpleNamespace(cached_tokens=0),
                                 completion_tokens_details=SimpleNamespace(reasoning_tokens=0))
    parsed = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
        refusal=None, parsed=input_parser.ResearchInput(research_question='Q?')))], usage=chat_usage)
    client = SimpleNamespace(beta=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
        parse=lambda **kwargs: parsed))))
    monkeypatch.setattr(input_parser, 'OpenAI', lambda **kwargs: client)
    input_parser.parse_research_input('Q?', tracker=t)

    by_component = {r['component']: r for r in t.ledger}
    # Crossref is recorded by the verifier (tests/test_crossref.py, ADR-004) and
    # report_judge by the offline judge (tests/test_experiment_tools.py, ADR-003).
    assert set(by_component) == set(api_usage.COMPONENTS) - {'crossref', 'report_judge'}
    for number, component in enumerate(LLM_COMPONENTS, 1):
        record = by_component[component]
        assert (record['input_tokens'], record['output_tokens'], record['cached_input_tokens'],
                record['reasoning_tokens']) == (100 * number, 10, 5, 0)
        assert record['model'] == 'gpt-6-luna' and record['iteration'] == 2 and record['request_bytes'] > 0
    assert by_component['openalex']['model'] is None and by_component['openalex']['status'] == 'ok'
    parser = by_component['input_parser']
    assert (parser['input_tokens'], parser['output_tokens'], parser['budgeted']) == (30, 7, False)


def test_totals_are_derived_from_the_ledger_and_exclude_unbudgeted_calls():
    t = tracker(max_api_calls=50, max_tokens=10**6)
    call_llm(t, 'planner_initial', fake_create(responses_usage(100, 20)), model='gpt-6-luna', input=[])
    t.record('openalex', latency_seconds=0.5)
    t.record('input_parser', model='gpt-6-luna', usage=responses_usage(40, 5), budgeted=False)
    with pytest.raises(RuntimeError):
        call_llm(t, 'screening', Mock(side_effect=RuntimeError('boom')), model='gpt-6-luna',
                 input=[], estimated_tokens=900)
    budgeted = [r for r in t.ledger if r['budgeted']]
    assert t.execution['api_calls'] == len(budgeted) == 3
    assert t.execution['tokens_used'] == sum(record_tokens(r) for r in budgeted) == 120 + 900
    assert t.execution['api_latency_seconds'] == round(sum(r['latency_seconds'] or 0 for r in t.ledger), 6)
    failed = t.ledger[-1]
    assert failed['status'] == 'RuntimeError' and failed['usage_estimated'] is True
    summary = t.execution['usage_summary']
    assert summary['unbudgeted_total']['calls'] == 1
    assert summary['run_total']['total_tokens'] == 120 + 45 + 900


def test_totals_match_the_ledger_after_a_full_pipeline_run(tmp_path):
    summary = run_scenario(tmp_path, options=['--max-iterations', '2', '--max-api-calls', '200',
                                              '--max-tokens', '10000000', '--max-results-per-query', '3'])
    state = json.loads(next((tmp_path / 'reports').glob('run_*/research_state.json')).read_text())
    execution = state['execution']
    budgeted = [r for r in execution['usage_ledger'] if r['budgeted']]
    assert execution['api_calls'] == len(budgeted) == summary['api_calls']
    assert execution['tokens_used'] == sum(record_tokens(r) for r in budgeted)
    assert execution['usage_summary'] == summarise_ledger(execution['usage_ledger'])
    assert {r['component'] for r in budgeted} >= {'planner_initial', 'planner_requery', 'screening',
                                                    'assessment', 'openalex'}
    report = state['draft_report']
    assert '### API usage by component' in report and '| planner_initial | yes |' in report
    assert 'not a billing figure' in report and 'checked 2026-12-19' in report


def test_latency_is_measured_around_the_call_only(monkeypatch):
    clock = itertools.count(start=10.0, step=0.25)
    monkeypatch.setattr(api_usage, 'perf_counter', lambda: next(clock))
    t = tracker()
    call_llm(t, 'assessment', fake_create(responses_usage()), model='gpt-6-luna', input=[])
    assert t.ledger[0]['latency_seconds'] == 0.25
    assert t.execution['api_latency_seconds'] == 0.25


def test_missing_usage_fields_are_null_not_zero():
    t = tracker()
    call_llm(t, 'screening', fake_create(responses_usage(50, 5)), model='gpt-6-luna', input=[])
    call_llm(t, 'screening', fake_create(None), model='gpt-6-luna', input=[])
    with_usage, without_usage = t.ledger
    assert with_usage['cached_input_tokens'] is None and with_usage['reasoning_tokens'] is None
    assert all(without_usage[f] is None for f in ('input_tokens', 'output_tokens', 'total_tokens',
                                                   'cached_input_tokens', 'reasoning_tokens'))
    screening = t.execution['usage_summary']['components']['screening']
    assert screening['cached_input_tokens'] is None and screening['reasoning_tokens'] is None
    assert screening['cost_complete'] is False  # one call could not be priced


def test_openalex_retries_are_separate_attempts(monkeypatch):
    replies = iter([openalex_reply(503), openalex_reply(503), openalex_reply(200)])
    monkeypatch.setattr(retrieval.requests, 'get', lambda *a, **k: next(replies))
    t = tracker()
    retrieval.retrieve_publications('query', tracker=t, retry_delay=0)
    assert [(r['component'], r['attempt'], r['status']) for r in t.ledger] == [
        ('openalex', 1, 'http_503'), ('openalex', 2, 'http_503'), ('openalex', 3, 'ok')]
    assert t.execution['api_calls'] == 3


def test_cost_uses_cached_rate_and_records_price_source():
    t = tracker()
    call_llm(t, 'assessment', fake_create(responses_usage(1_000_000, 1_000_000, cached=400_000)),
             model='gpt-6-luna', input=[])
    summary = t.execution['usage_summary']
    expected = 0.6 * 0.10 + 0.4 * 0.01 + 1.0 * 0.50  # gpt-6-luna list prices
    assert summary['run_total']['estimated_cost_usd'] == pytest.approx(expected)
    assert summary['prices']['gpt-6-luna'] == {
        'source': 'https://developers.openai.com/api/docs/models/gpt-6-luna', 'checked': '2026-12-19'}
    line = api_usage.cost_line(summary)
    assert 'checked 2026-12-19' in line and 'not a billing figure' in line


def test_estimate_check_compares_estimates_with_reported_usage():
    execution = {'api_calls': 0, 'tokens_used': 0}
    tracker = APIUsageTracker(execution, UsageLimits())
    usage = lambda total: SimpleNamespace(input_tokens=total - 10, output_tokens=10, total_tokens=total)
    tracker.record('screening', usage=usage(80), estimated_tokens=100)
    tracker.record('screening', usage=usage(120), estimated_tokens=100)
    # The estimate stands in for unreported usage, so it cannot test the estimator.
    tracker.record('screening', status='APITimeoutError', usage=None, estimated_tokens=100, usage_estimated=True)
    tracker.record('openalex')
    check = execution['usage_summary']['components']['screening']['estimate_check']
    assert check == {'calls': 2, 'estimated_tokens': 200, 'actual_tokens': 200,
                     'exceeded_calls': 1, 'max_actual_to_estimate': 1.2}
    # OpenAlex requests have no token estimate, so they are not in the check.
    assert execution['usage_summary']['components']['openalex']['estimate_check']['calls'] == 0
    assert estimate_check_line(execution['usage_summary']) == (
        'Estimate check: actual tokens exceeded the estimate in 1 of 2 calls (largest actual/estimate 1.2).')
    assert '| screening | 2 | 200 | 200 | 1 | 1.2 |' in usage_report_lines(execution['usage_summary'])
