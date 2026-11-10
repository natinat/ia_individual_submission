"""Offline unit tests for the refactored Planner (no API calls)."""
import types
from unittest.mock import Mock

import pytest
from agent import planner

RQ = "How do research agents support literature exploration?"
SQS = [planner.Subquestion(id=f"SQ{i}", question=f"Question {i}?") for i in range(1, 4)]


def query(text, *ids):
    return planner.SearchQuery(query=text, subquestion_ids=list(ids))


def plan(queries, subquestions=None, rq=RQ):
    return planner.ResearchPlan(
        research_question=rq,
        subquestions=SQS if subquestions is None else subquestions,
        search_queries=queries,
        reasoning="Test rationale",
    )


def fake_response(monkeypatch, result):
    parse = Mock(return_value=types.SimpleNamespace(output_parsed=result))
    monkeypatch.setattr(planner, "client", types.SimpleNamespace(responses=types.SimpleNamespace(parse=parse)))
    return parse


def test_initial_plan_accepts_shared_query(monkeypatch):
    result = plan([query("retrieval screening", "SQ1", "SQ2"), query("synthesis", "SQ3")])
    parse = fake_response(monkeypatch, result)
    assert planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode="initial")) == result
    assert parse.call_count == 1


def test_initial_rejects_missing_mapping(monkeypatch):
    fake_response(monkeypatch, plan([query("retrieval", "SQ1"), query("screening", "SQ2")]))
    with pytest.raises(ValueError, match="Exactly one"):
        planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode="initial"))


def test_initial_rejects_too_few_subquestions(monkeypatch):
    fake_response(monkeypatch, plan([query("one", "SQ1"), query("two", "SQ2")], SQS[:2]))
    with pytest.raises(ValueError, match="3–4"):
        planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode="initial"))


def test_requery_accepts_only_targets_and_shared_query(monkeypatch):
    result = plan([query("alternative research terminology", "SQ1", "SQ3")])
    fake_response(monkeypatch, result)
    request = planner.PlannerRequest(
        original_rq=RQ, mode="requery", targets=["SQ1", "SQ3"],
        existing_subquestions=SQS, queries_already_run=[query("old terms", "SQ1")],
    )
    assert planner.plan_research(request) == result


def test_requery_rejects_modified_subquestion(monkeypatch):
    modified = [planner.Subquestion(id="SQ1", question="Changed?"), *SQS[1:]]
    fake_response(monkeypatch, plan([query("new", "SQ1")], modified))
    with pytest.raises(ValueError, match="preserve"):
        planner.plan_research(planner.PlannerRequest(
            original_rq=RQ, mode="requery", targets=["SQ1"], existing_subquestions=SQS
        ))


@pytest.mark.parametrize("bad_queries,pattern", [
    ([query("new", "SQ1"), query("another", "SQ1")], "Exactly one"),
    ([query("new", "SQ2")], "non-requested"),
    ([query("  OLD   TERMS ", "SQ1")], "previously executed"),
    ([query("new", "SQ1"), query(" NEW ", "SQ1")], "duplicate"),
])
def test_requery_rejects_invalid_queries(monkeypatch, bad_queries, pattern):
    fake_response(monkeypatch, plan(bad_queries))
    with pytest.raises(ValueError, match=pattern):
        planner.plan_research(planner.PlannerRequest(
            original_rq=RQ, mode="requery", targets=["SQ1"],
            existing_subquestions=SQS, queries_already_run=[query("old terms", "SQ1")]
        ))


def test_invalid_request_fails_before_api(monkeypatch):
    parse = fake_response(monkeypatch, None)
    with pytest.raises(ValueError, match="existing subquestions"):
        planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode="requery", targets=["SQ1"]))
    parse.assert_not_called()


def test_original_question_cannot_change(monkeypatch):
    fake_response(monkeypatch, plan([query("one", "SQ1"), query("two", "SQ2"), query("three", "SQ3")], rq="Different"))
    with pytest.raises(ValueError, match="original research question"):
        planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode="initial"))


@pytest.mark.parametrize('returned_id', ['sq2', ' SQ2 ', ' Sq2 '])
def test_requery_canonicalises_target_id_case_and_whitespace(monkeypatch, returned_id):
    fake_response(monkeypatch, plan([query('new terms', returned_id)]))
    request = planner.PlannerRequest(
        original_rq=RQ, mode='requery', targets=['SQ2'], existing_subquestions=SQS,
    )
    result = planner.plan_research(request)
    assert result.search_queries[0].subquestion_ids == ['SQ2']
    assert result.subquestions == SQS


def test_initial_canonicalises_query_references(monkeypatch):
    fake_response(monkeypatch, plan([
        query('first terms', 'sq1'), query('second terms', 'sq2'), query('third terms', 'sq3'),
    ]))
    result = planner.plan_research(planner.PlannerRequest(original_rq=RQ, mode='initial'))
    assert [q.subquestion_ids for q in result.search_queries] == [['SQ1'], ['SQ2'], ['SQ3']]


@pytest.mark.parametrize('ids,pattern', [
    (['sq1'], 'non-requested'),
    (['sq999'], 'non-requested'),
    (['SQ2', 'sq2'], 'unique'),
])
def test_id_canonicalisation_preserves_target_and_duplicate_checks(monkeypatch, ids, pattern):
    fake_response(monkeypatch, plan([query('new terms', *ids)]))
    with pytest.raises(ValueError, match=pattern):
        planner.plan_research(planner.PlannerRequest(
            original_rq=RQ, mode='requery', targets=['SQ2'], existing_subquestions=SQS,
        ))


def test_ambiguous_id_case_is_not_guessed(monkeypatch):
    subquestions = [
        planner.Subquestion(id='Sq2', question='First aspect?'),
        planner.Subquestion(id='sQ2', question='Second aspect?'),
        SQS[2],
    ]
    fake_response(monkeypatch, plan([query('new terms', 'sq2')], subquestions))
    with pytest.raises(ValueError, match='non-requested'):
        planner.plan_research(planner.PlannerRequest(
            original_rq=RQ, mode='requery', targets=['Sq2'], existing_subquestions=subquestions,
        ))


def requery_wire_request(targets=None):
    return planner.PlannerRequest(
        original_rq=RQ, mode='requery', targets=targets or ['subq2'],
        existing_subquestions=[planner.Subquestion(id=f'subq{i}', question=f'Aspect {i}?') for i in range(1, 4)],
        queries_already_run=[query('previous search', 'subq2')],
    )


def wire_payload(request, queries):
    return {'research_question': request.original_rq,
            'subquestions': [sq.model_dump() for sq in request.existing_subquestions],
            'search_queries': queries, 'reasoning': 'Targeted refinement'}


def test_requery_response_requires_exactly_one_slot_for_subq2():
    from openai.lib._pydantic import to_strict_json_schema
    from tests.api_schema_checks import assert_closed_schema
    request = requery_wire_request()
    model = planner._requery_response_format(request)
    schema = to_strict_json_schema(model)
    assert_closed_schema(schema)
    assert schema['$defs']['RequeryQueries']['required'] == ['target_1']
    assert schema['$defs']['RequeryTarget1']['properties']['subquestion_id']['const'] == 'subq2'
    response = model.model_validate(wire_payload(request, {'target_1': {'subquestion_id': 'subq2', 'query': 'alternative search'}}))
    result = planner._decode_requery_response(response)
    assert type(result) is planner.ResearchPlan
    assert result.search_queries == [query('alternative search', 'subq2')]


@pytest.mark.parametrize('queries', [
    {},
    {'target_1': {'subquestion_id': 'subq2', 'query': 'a'},
     'target_2': {'subquestion_id': 'subq2', 'query': 'b'},
     'target_3': {'subquestion_id': 'subq2', 'query': 'c'}},
    [{'query': text, 'subquestion_ids': ['subq2']} for text in ['a', 'b', 'c']],
    {'target_1': {'subquestion_id': 'subq1', 'query': 'wrong target'}},
])
def test_requery_wire_rejects_missing_excess_or_wrong_mappings(queries):
    from pydantic import ValidationError
    request = requery_wire_request()
    with pytest.raises(ValidationError):
        planner._requery_response_format(request).model_validate(wire_payload(request, queries))


def test_requery_wire_preserves_shared_queries_without_discarding_targets(monkeypatch):
    import json
    request = requery_wire_request(['subq1', 'subq3'])
    payload = wire_payload(request, {
        'target_1': {'subquestion_id': 'subq1', 'query': 'Shared scholarly query'},
        'target_2': {'subquestion_id': 'subq3', 'query': ' SHARED scholarly query '},
    })
    def parse(**kwargs):
        return types.SimpleNamespace(output_parsed=kwargs['text_format'].model_validate_json(json.dumps(payload)))
    mock = Mock(side_effect=parse)
    monkeypatch.setattr(planner, 'client', types.SimpleNamespace(responses=types.SimpleNamespace(parse=mock)))
    result = planner.plan_research(request)
    assert result.search_queries == [query('Shared scholarly query', 'subq1', 'subq3')]
    assert result.subquestions == request.existing_subquestions
    assert result.research_question == request.original_rq
    mock.assert_called_once()


def test_preparsed_three_queries_for_subq2_are_still_rejected(monkeypatch):
    request = requery_wire_request()
    fake_response(monkeypatch, plan([query(text, 'subq2') for text in ['a', 'b', 'c']],
                                   request.existing_subquestions))
    with pytest.raises(ValueError, match="Exactly one query mapping required per target:.*subq2.*3"):
        planner.plan_research(request)
