"""Offline Screening Judge unit tests. No OpenAI or OpenAlex requests."""
import sys
from types import SimpleNamespace, ModuleType

# Offline fallback for test environments without the OpenAI SDK.
try:
    import openai
except ImportError:
    sdk = ModuleType("openai")
    sdk.OpenAI = lambda: SimpleNamespace()
    sys.modules["openai"] = sdk

from unittest.mock import Mock

import pytest

from agent import screening_judge as judge

RQ = "How do AI agents support academic literature exploration?"
SQS = [
    {"id": "SQ1", "question": "How do agents improve retrieval?"},
    {"id": "SQ2", "question": "How do agents improve screening?"},
]
PAPERS = [
    {"publication_id": "W1", "title": "Agent search", "abstract": "Agents retrieve scholarly work."},
    {"publication_id": "W2", "title": "Agent filtering", "abstract": "Agents filter scholarly work."},
]


def item(pid, score=4, mappings=None, findings=None, limitations=None):
    return judge.ScreeningItem(
        publication_id=pid, relevance_score=score,
        relevance_justification="Directly relevant to the question.",
        key_findings=["Reported a retrieval method"] if findings is None else findings,
        limitations=[] if limitations is None else limitations,
        mapped_subquestion_ids=["SQ1"] if mappings is None else mappings,
        mapping_justification="The abstract discusses the mapped topic.",
    )


def mock_llm(monkeypatch, *items):
    parse = Mock(return_value=SimpleNamespace(
        output_parsed=judge.BatchScreeningResult(results=list(items))
    ))
    monkeypatch.setattr(judge, "client", SimpleNamespace(responses=SimpleNamespace(parse=parse)))
    return parse


def test_valid_batch_and_multi_mapping(monkeypatch):
    parse = mock_llm(monkeypatch, item("W1", mappings=["SQ1", "SQ2"]), item("W2", mappings=[]))
    result = judge.evaluate_screening_batch(RQ, SQS, PAPERS)
    assert result.results[0].mapped_subquestion_ids == ["SQ1", "SQ2"]
    assert result.results[1].mapped_subquestion_ids == []
    assert parse.call_count == 1


def test_duplicate_mapping_ids_are_normalised(monkeypatch):
    mock_llm(monkeypatch, item("W1", mappings=["SQ1", "SQ1"]))
    result = judge.evaluate_screening_batch(RQ, SQS, PAPERS[:1])
    assert result.results[0].mapped_subquestion_ids == ["SQ1"]


@pytest.mark.parametrize("results", [
    [item("W1")],
    [item("W1"), item("W1")],
    [item("W1"), item("WRONG")],
])
def test_missing_duplicate_or_unknown_publication_ids(monkeypatch, results):
    mock_llm(monkeypatch, *results)
    with pytest.raises(ValueError, match="missing, duplicate or unexpected"):
        judge.evaluate_screening_batch(RQ, SQS, PAPERS)


def test_unknown_subquestion_rejected(monkeypatch):
    mock_llm(monkeypatch, item("W1", mappings=["SQ999"]))
    with pytest.raises(ValueError, match="Unknown subquestion"):
        judge.evaluate_screening_batch(RQ, SQS, PAPERS[:1])


@pytest.mark.parametrize("findings,limitations", [
    (["one", "two", "three", "four"], []),
    ([], ["one", "two", "three"]),
    ([""], []),
])
def test_invalid_extractions_rejected(monkeypatch, findings, limitations):
    mock_llm(monkeypatch, item("W1", findings=findings, limitations=limitations))
    with pytest.raises(ValueError, match="extraction"):
        judge.evaluate_screening_batch(RQ, SQS, PAPERS[:1])


def test_missing_abstract_rejected_before_llm(monkeypatch):
    parse = mock_llm(monkeypatch)
    with pytest.raises(ValueError, match="nonempty abstract"):
        judge.evaluate_screening_batch(RQ, SQS, [{**PAPERS[0], "abstract": ""}])
    parse.assert_not_called()


def test_empty_batch_skips_llm(monkeypatch):
    parse = mock_llm(monkeypatch)
    assert judge.evaluate_screening_batch(RQ, SQS, []).results == []
    parse.assert_not_called()


def test_selection_keeps_only_relevant_distinct_ids():
    papers = [
        {"publication_id": "W1", "relevance_score": 4},
        {"publication_id": "W2", "relevance_score": 2},
        {"publication_id": "W3", "relevance_score": 3},
    ]
    selected = judge.select_publications_per_subquestion(
        papers, {"SQ1": ["W2", "W1", "W3", "W1"]}, max_per_subquestion=2
    )
    assert selected == {"SQ1": ["W1", "W3"]}


def test_selection_rejects_unknown_publication():
    with pytest.raises(ValueError, match="Unknown publication"):
        judge.select_publications_per_subquestion([], {"SQ1": ["MISSING"]})
