"""Offline integration tests for the new Controller. No network calls.

Run from project root: python -m pytest -q tests/test_controller_integration.py
"""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock
import sys
import types

# Permit offline imports when the OpenAI SDK is unavailable in the test runner.
try:
    from openai import OpenAI
except ImportError:
    fake_openai = types.ModuleType("openai")
    fake_openai.OpenAI = lambda *args, **kwargs: object()
    sys.modules["openai"] = fake_openai

import pytest

from agent import controller as module
from agent.planner import ResearchPlan, SearchQuery, Subquestion
from agent.shared_state import ResearchState

RQ = 'How can agents support academic literature exploration?'
SQS = [Subquestion(id=f'SQ{i}', question=f'Aspect {i}?') for i in range(1, 4)]
INITIAL = ResearchPlan(research_question=RQ, subquestions=SQS,
                       search_queries=[SearchQuery(query=f'initial {i}', subquestion_ids=[f'SQ{i}']) for i in range(1, 4)],
                       reasoning='Three complementary aspects')


def paper(pid):
    return {'publication_id': pid, 'title': f'Paper {pid}', 'abstract': f'Abstract {pid}',
            'authors': 'Author A', 'doi': f'https://doi.org/{pid}'}


def screening(*, publications, **kwargs):
    results = []
    for p in publications:
        results.append(SimpleNamespace(publication_id=p['publication_id'], relevance_score=4,
                                       relevance_justification='Relevant', key_findings=['Finding'],
                                       gaps_by_subquestion={
                                           sqid: [f'Gap for {sqid}']
                                           for sqid in p.get('retrieved_for_subquestion_ids', [])
                                       }))
    return SimpleNamespace(results=results)


@pytest.fixture
def harness(monkeypatch, tmp_path):
    calls = {'planner': [], 'retrieval': [], 'assessment': []}

    def plan(request, tracker=None):
        calls['planner'].append(request)
        if request.mode == 'initial':
            return INITIAL
        return ResearchPlan(research_question=RQ, subquestions=SQS,
                            search_queries=[SearchQuery(query=f'requery {sq}', subquestion_ids=[sq]) for sq in request.targets],
                            reasoning='Targeted refinement')

    def retrieval(*, query, **kwargs):
        tracker = kwargs.get('tracker')
        if tracker is not None:
            tracker.check_budget()
            tracker.record_openalex_call()
        calls['retrieval'].append(query)
        return deepcopy(harness.results.get(query, []))

    def assessment(**kwargs):
        calls['assessment'].append(kwargs)
        return SimpleNamespace(model_dump=lambda: {'synthesised_findings_gaps': 'Synthesis',
                                                    'justification': 'Evidence considered', 'evidence_sufficient': False})

    monkeypatch.setattr(module, 'plan_research', plan)
    monkeypatch.setattr(module, 'search_openalex', retrieval)
    monkeypatch.setattr(module, 'evaluate_screening_batch', screening)
    monkeypatch.setattr(module, 'evaluate_assessment', assessment)
    monkeypatch.setattr(module, 'write_report', lambda state, output_path=None: 'Mock report')
    harness.results = {}
    harness.calls = calls
    return harness


def run(max_iterations=2, max_api_calls=50, max_tokens=100000):
    state = ResearchState(research_question=RQ).model_dump()
    return module.ResearchController(max_iterations=max_iterations, max_api_calls=max_api_calls,
                                     max_tokens=max_tokens).run(RQ, state)


def test_coverage_met_stops_without_requery(harness):
    for i in range(1, 4):
        harness.results[f'initial {i}'] = [paper(f'SQ{i}_a'), paper(f'SQ{i}_b')]
    result = run()
    assert result['execution']['status'] == 'coverage_met'
    assert result['assessment_results']['coverage_counts'] == {'SQ1': 2, 'SQ2': 2, 'SQ3': 2}
    assert [p.mode for p in harness.calls['planner']] == ['initial']
    assert len(harness.calls['assessment']) == 1
    assert result['execution']['iteration'] == 1
    assert result['assessment_results']['evidence_sufficient'] is False


def test_requery_only_undercovered_and_keep_subquestions(harness):
    harness.results.update({'initial 1': [paper('SQ1_a'), paper('SQ1_b')],
                            'initial 2': [paper('SQ2_a')],
                            'initial 3': [paper('SQ3_a'), paper('SQ3_b')],
                            'requery SQ2': [paper('SQ2_b')]})
    result = run()
    assert result['execution']['status'] == 'coverage_met'
    assert harness.calls['planner'][1].mode == 'requery'
    assert harness.calls['planner'][1].targets == ['SQ2']
    assert result['plan']['subquestions'] == [sq.model_dump() for sq in SQS]
    assert harness.calls['retrieval'][-1] == 'requery SQ2'
    assert len(result['search_history']) == 4
    assert len(harness.calls['assessment']) == 1


def test_iteration_cap_is_not_misreported_as_sufficiency(harness):
    harness.results.update({'initial 1': [paper('SQ1_a')],
                            'initial 2': [], 'initial 3': []})
    result = run(max_iterations=1)
    assert result['execution']['status'] == 'operational_limit_reached'
    assert result['execution']['unresolved_subquestion_ids'] == ['SQ1', 'SQ2', 'SQ3']
    assert len(harness.calls['planner']) == 1
    assert len(harness.calls['assessment']) == 1


def test_deduplication_across_queries_and_iterations(harness):
    harness.results.update({'initial 1': [paper('SQ1_a'), paper('SQ1_b')],
                            'initial 2': [paper('SQ1_a')],
                            'initial 3': [paper('SQ3_a'), paper('SQ3_b')],
                            'requery SQ2': [paper('SQ1_a'), paper('SQ2_b')]})
    result = run()
    ids = [p['publication_id'] for p in result['publications']]
    assert len(ids) == len(set(ids)) == 5
    assert result['assessment_results']['coverage_counts'] == {'SQ1': 2, 'SQ2': 2, 'SQ3': 2}
    assert len(result['search_history']) == 4
    assert len(harness.calls['assessment']) == 1
    shared = next(p for p in result['publications'] if p['publication_id'] == 'SQ1_a')
    assert set(shared['retrieved_for_subquestion_ids']) == {'SQ1', 'SQ2'}


def test_api_budget_stops_and_preserves_coverage(harness):
    result = run(max_api_calls=1)
    assert result['execution']['status'] == 'operational_limit_reached'
    assert result['assessment_results']['coverage_counts'] == {'SQ1': 0, 'SQ2': 0, 'SQ3': 0}
    assert len(harness.calls['retrieval']) == 1
    assert len(harness.calls['assessment']) == 1  # mocked assessment does not check tracker


def test_postloop_assessment_sees_extracted_evidence(harness):
    for i in range(1, 4):
        harness.results[f'initial {i}'] = [paper(f'SQ{i}_a'), paper(f'SQ{i}_b')]
    result = run()
    assessed = harness.calls['assessment'][0]
    assert all(p['key_findings'] == ['Finding'] for p in assessed['publications'])
    assert all(
        p['gaps_by_subquestion'] == {
            sqid: [f'Gap for {sqid}']
            for sqid in p['retrieved_for_subquestion_ids']
        }
        for p in assessed['publications']
    )
    assert assessed['coverage_counts'] == {'SQ1': 2, 'SQ2': 2, 'SQ3': 2}
    assert result['draft_report'] == 'Mock report'


def test_screening_only_once_when_duplicate_retrieved_again(harness, monkeypatch):
    harness.results.update({
        'initial 1': [paper('SQ1_a'), paper('SQ1_b')],
        'initial 2': [paper('SQ1_a'), paper('SQ2_a')],
        'initial 3': [paper('SQ3_a'), paper('SQ3_b')],
        'requery SQ2': [paper('SQ2_a'), paper('SQ2_b')],
    })
    screened = []
    def record_screening(*, publications, **kwargs):
        screened.extend(p['publication_id'] for p in publications)
        return screening(publications=publications)
    monkeypatch.setattr(module, 'evaluate_screening_batch', record_screening)
    run()
    assert len(screened) == len(set(screened)) == 5
