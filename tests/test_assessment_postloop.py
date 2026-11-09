"""Offline tests: run with python -m pytest -q tests/test_assessment_postloop.py"""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from agent.assessment_judge import EvidenceAssessment, evaluate_assessment
from agent.planner import ResearchPlan, Subquestion, SearchQuery

RQ = "How can research agents support academic literature exploration?"
PLAN = ResearchPlan(
    research_question=RQ,
    subquestions=[Subquestion(id="SQ1", question="How does retrieval work?")],
    search_queries=[SearchQuery(query="academic retrieval agents", subquestion_ids=["SQ1"])],
    reasoning="Test plan",
)
PAPERS = [{"publication_id": "W1", "title": "Paper 1", "relevance_score": 4,
           "key_findings": ["Finding"], "limitations": []}]


def test_postloop_assessment_is_synthesis_only(monkeypatch):
    from agent import assessment_judge as module
    expected = EvidenceAssessment(
        synthesised_findings_gaps="W1 supports retrieval; evidence remains limited.",
        evidence_strengths=["W1 supports retrieval"], evidence_limitations=[],
        contradictions=[], future_research_directions=["Evaluate more contexts"],
        justification="Only one retrieved paper", evidence_sufficient=False,
    )
    parse = Mock(return_value=SimpleNamespace(output_parsed=expected))
    monkeypatch.setattr(module.client.responses, "parse", parse)
    actual = evaluate_assessment(PLAN, PAPERS, {"SQ1": ["W1"]}, {"SQ1": 1}, "operational_limit_reached")
    assert actual == expected
    assert parse.call_count == 1
    assert "search_queries" not in actual.model_dump()
    assert actual.evidence_sufficient is False
    assert "search_queries" not in actual.model_dump()


def test_rejects_inconsistent_coverage(monkeypatch):
    from agent import assessment_judge as module
    parse = Mock()
    monkeypatch.setattr(module.client.responses, "parse", parse)
    with pytest.raises(ValueError, match="Coverage count inconsistent"):
        evaluate_assessment(PLAN, PAPERS, {"SQ1": ["W1"]}, {"SQ1": 2}, "coverage_met")
    parse.assert_not_called()


def test_rejects_unseen_mapped_paper():
    with pytest.raises(ValueError, match="Unknown mapped publication"):
        evaluate_assessment(PLAN, PAPERS, {"SQ1": ["W2"]}, {"SQ1": 1}, "operational_limit_reached")


def test_rejects_low_relevance_paper():
    papers = [{**PAPERS[0], "relevance_score": 2}]
    with pytest.raises(ValueError, match="screened-relevant"):
        evaluate_assessment(PLAN, papers, {"SQ1": ["W1"]}, {"SQ1": 1}, "operational_limit_reached")


def test_sufficiency_can_be_true_without_changing_execution_status(monkeypatch):
    from agent import assessment_judge as module
    expected = EvidenceAssessment(
        synthesised_findings_gaps="Evidence supports a preliminary answer.",
        evidence_strengths=["Consistent findings"], evidence_limitations=[],
        contradictions=[], future_research_directions=[],
        justification="Evidence is adequate for a qualified answer.",
        evidence_sufficient=True,
    )
    parse = Mock(return_value=SimpleNamespace(output_parsed=expected))
    monkeypatch.setattr(module.client.responses, "parse", parse)
    result = evaluate_assessment(PLAN, PAPERS, {"SQ1": ["W1"]}, {"SQ1": 1}, "operational_limit_reached")
    assert result.evidence_sufficient is True
    assert parse.call_count == 1
