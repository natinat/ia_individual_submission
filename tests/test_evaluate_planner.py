"""Offline checks of planner evaluation, metrics and unassigned human ratings."""
from copy import deepcopy
import json
from unittest.mock import Mock

import pytest

from agent.planner import ResearchPlan
from evaluation import evaluate_planner as evaluator


def valid_plan(request):
    subquestions = [sq.model_dump() for sq in request.existing_subquestions] or [
        {'id': f'SQ{i}', 'question': f'Aspect {i}?'} for i in range(1, 4)
    ]
    targets = request.targets or [sq['id'] for sq in subquestions]
    return {
        'research_question': request.original_rq, 'subquestions': subquestions,
        'search_queries': [{'query': f'new scholarly terms {sid}', 'subquestion_ids': [sid]} for sid in targets],
        'reasoning': 'Synthetic rationale',
    }


def test_default_cases_validate_and_list_without_api_calls(monkeypatch):
    call = Mock(side_effect=AssertionError('Unexpected paid call'))
    monkeypatch.setattr(evaluator, 'plan_research', call)
    cases = evaluator.load_cases(evaluator.DEFAULT_INPUT)
    assert len(cases) == 6
    assert {request.mode for _, request in cases} == {'initial', 'requery'}
    assert evaluator.main(['--validate']) == 0
    assert evaluator.main(['--list']) == 0
    call.assert_not_called()


def test_saved_plans_round_trip_and_leave_reviews_blank(tmp_path, monkeypatch):
    cases = evaluator.load_cases(evaluator.DEFAULT_INPUT)
    plans = tmp_path / 'plans.json'
    raw = {case['name']: valid_plan(request) for case, request in cases}
    plans.write_text(json.dumps(raw))
    before = plans.read_bytes()
    output = tmp_path / 'results.json'
    call = Mock(side_effect=AssertionError('Unexpected paid call'))
    monkeypatch.setattr(evaluator, 'plan_research', call)
    assert evaluator.main(['--plans', str(plans), '--output', str(output)]) == 0
    saved = json.loads(output.read_text())
    assert saved['summary']['accepted_cases'] == 6
    assert saved['summary']['acceptance_rate'] == 1
    assert saved['summary']['duplicate_query_rate'] == 0
    for row in saved['outcomes']:
        assert row['metrics']['target_coverage'] == 1
        assert row['raw_plan'] == raw[row['case']]
        assert all(item['score'] is None for item in row['human_review']['criteria'].values())
        assert ('requery_novelty' in row['human_review']['criteria']) == (row['mode'] == 'requery')
    assert plans.read_bytes() == before
    call.assert_not_called()
    with pytest.raises(SystemExit):
        evaluator.main(['--plans', str(plans), '--output', str(output)])


@pytest.mark.parametrize('mutation,failed_check', [
    ('rq', 'original_question_preserved'),
    ('count', 'initial_subquestion_count'),
    ('duplicate', 'queries_nonempty_and_distinct'),
    ('target', 'only_allowed_target_ids'),
    ('missing', 'exactly_one_mapping_per_target'),
])
def test_initial_structural_errors_are_measured(mutation, failed_check):
    request = evaluator.load_cases(evaluator.DEFAULT_INPUT)[0][1]
    plan = valid_plan(request)
    if mutation == 'rq':
        plan['research_question'] = 'Changed question'
    elif mutation == 'count':
        plan['subquestions'] = plan['subquestions'][:2]
    elif mutation == 'duplicate':
        plan['search_queries'][1]['query'] = plan['search_queries'][0]['query'].upper()
    elif mutation == 'target':
        plan['search_queries'][0]['subquestion_ids'] = ['UNKNOWN']
    elif mutation == 'missing':
        plan['search_queries'].pop()
    outcome = evaluator.evaluate_plan(request, plan)
    assert outcome['status'] == 'invalid_structure'
    assert outcome['checks'][failed_check] is False
    if mutation == 'duplicate':
        assert outcome['metrics']['duplicate_query_count'] == 1
    if mutation == 'missing':
        assert outcome['metrics']['target_coverage'] == pytest.approx(2 / 3)


def test_schema_rejection_is_counted_without_inventing_metrics():
    request = evaluator.load_cases(evaluator.DEFAULT_INPUT)[0][1]
    outcome = evaluator.evaluate_plan(request, {'reasoning': 'Incomplete'})
    assert outcome['status'] == 'invalid_schema'
    assert 'metrics' not in outcome
    summary = evaluator.summarise([outcome])
    assert summary['acceptance_rate'] == 0
    assert summary['checks']['schema_valid'] == {'passed': 0, 'evaluated': 1, 'pass_rate': 0}
    assert summary['duplicate_query_rate'] is None


def test_requery_measures_normalisation_and_preservation():
    request = evaluator.load_cases(evaluator.DEFAULT_INPUT)[3][1]
    plan = valid_plan(request)
    plan['search_queries'][0]['subquestion_ids'] = [' sq2 ']
    before = deepcopy(plan)
    outcome = evaluator.evaluate_plan(request, plan)
    assert outcome['status'] == 'accepted'
    assert outcome['raw_checks']['only_allowed_target_ids'] is False
    assert outcome['checks']['only_allowed_target_ids'] is True
    assert outcome['id_normalisation_applied'] is True
    assert plan == before
    plan['subquestions'][0]['question'] = 'Modified wording'
    plan['search_queries'][0]['query'] = request.queries_already_run[0].query
    outcome = evaluator.evaluate_plan(request, plan)
    assert outcome['checks']['existing_subquestions_preserved'] is False
    assert outcome['checks']['queries_not_previously_executed'] is False
    assert outcome['metrics']['repeated_previous_query_count'] == 1


@pytest.mark.parametrize('problem', ['duplicate_name', 'invalid_targets', 'initial_context'])
def test_invalid_case_files_fail_preflight(tmp_path, problem):
    data = json.loads(evaluator.DEFAULT_INPUT.read_text())
    if problem == 'duplicate_name':
        data['cases'][1]['name'] = data['cases'][0]['name']
    elif problem == 'invalid_targets':
        data['cases'][3]['request']['targets'] = ['UNKNOWN']
    else:
        data['cases'][0]['request']['targets'] = ['SQ1']
    path = tmp_path / 'invalid.json'
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        evaluator.load_cases(path)


def test_live_path_records_rejections_and_stops_on_service_error(tmp_path, monkeypatch):
    cases = evaluator.load_cases(evaluator.DEFAULT_INPUT)
    call = Mock(side_effect=[
        ResearchPlan.model_validate(valid_plan(cases[0][1])),
        ValueError('Rejected query mapping'),
        RuntimeError('Synthetic service error'),
    ])
    monkeypatch.setattr(evaluator, 'plan_research', call)
    output = tmp_path / 'results.json'
    assert evaluator.main(['--output', str(output)]) == 1
    saved = json.loads(output.read_text())
    assert [row['status'] for row in saved['outcomes']] == ['accepted', 'validation_rejection', 'service_error']
    assert saved['outcomes'][0]['raw_plan'] is None
    assert saved['outcomes'][0]['raw_checks'] is None
    assert saved['summary']['acceptance_rate'] == pytest.approx(1 / 3)
    assert call.call_count == 3
    assert call.call_args.args[0] == cases[2][1]


def test_unknown_cases_missing_plans_and_missing_output_do_not_call_api(tmp_path, monkeypatch):
    call = Mock(side_effect=AssertionError('Unexpected paid call'))
    monkeypatch.setattr(evaluator, 'plan_research', call)
    with pytest.raises(SystemExit):
        evaluator.main(['--case', 'UNKNOWN', '--validate'])
    with pytest.raises(SystemExit):
        evaluator.main([])
    plans = tmp_path / 'empty.json'
    plans.write_text('{}')
    with pytest.raises(SystemExit):
        evaluator.main(['--plans', str(plans), '--output', str(tmp_path / 'out.json')])
    call.assert_not_called()
