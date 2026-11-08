"""Offline unit tests for the refactored Planner (no API calls)."""
import importlib.util
import os
import sys
import types
from pathlib import Path
from unittest.mock import Mock

import pytest

# Load the standalone uploaded planner without requiring the full agent package.
agent = sys.modules.setdefault("agent", types.ModuleType("agent"))
agent.__path__ = []
usage = sys.modules.setdefault("agent.api_usage", types.ModuleType("agent.api_usage"))
usage.APIUsageTracker = type("APIUsageTracker", (), {})
os.environ.setdefault("OPENAI_API_KEY", "test-key-not-used")
spec = importlib.util.spec_from_file_location(
    "agent.planner",
    Path(__file__).resolve().parents[1] / "agent" / "planner.py"
)
planner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = planner
spec.loader.exec_module(planner)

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
