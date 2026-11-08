"""Offline tests for OpenAlex retrieval; no network access."""
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from agent import openalex_retrieval as retrieval
from agent.api_usage import APIUsageTracker, UsageLimits, BudgetExceededError


def response(status=200):
    obj = Mock()
    obj.status_code = status
    obj.raise_for_status.side_effect = (Exception(f'HTTP {status}') if status >= 400 else None)
    obj.json.return_value = {"results": [{
        "id": "https://openalex.org/W1", "title": "Paper", "abstract_inverted_index": {"hello": [0], "world": [1]},
        "authorships": [{"author": {"display_name": "A"}}], "publication_year": 2024,
    }]}
    return obj


def tracker(limit=5):
    return APIUsageTracker({"api_calls": 0, "tokens_used": 0}, UsageLimits(max_api_calls=limit))


def test_production_fields_exclude_annotation_and_mislabel(monkeypatch):
    monkeypatch.setattr(retrieval.requests, 'get', lambda *a, **k: response())
    papers = retrieval.retrieve_publications('query', retry_delay=0)
    assert len(papers) == 1
    assert papers[0]['abstract'] == 'hello world'
    assert not {'research_question', 'human_relevance_score', 'human_relevant'} & papers[0].keys()


def test_retries_429_and_counts_every_attempt(monkeypatch):
    replies = iter([response(429), response(200)])
    monkeypatch.setattr(retrieval.requests, 'get', lambda *a, **k: next(replies))
    t = tracker()
    assert len(retrieval.retrieve_publications('query', tracker=t, retry_delay=0)) == 1
    assert t.execution['api_calls'] == 2


def test_budget_stops_before_retry(monkeypatch):
    calls = []
    def get(*args, **kwargs):
        calls.append(1)
        return response(503)
    monkeypatch.setattr(retrieval.requests, 'get', get)
    t = tracker(limit=1)
    with pytest.raises(BudgetExceededError):
        retrieval.retrieve_publications('query', tracker=t, retry_delay=0)
    assert len(calls) == 1
    assert t.execution['api_calls'] == 1


def test_no_retry_on_client_error(monkeypatch):
    calls = []
    def get(*args, **kwargs):
        calls.append(1)
        return response(400)
    monkeypatch.setattr(retrieval.requests, 'get', get)
    with pytest.raises(Exception, match='HTTP 400'):
        retrieval.retrieve_publications('query', retry_delay=0)
    assert len(calls) == 1


def test_timeout_retry(monkeypatch):
    replies = iter([retrieval.requests.Timeout('timeout'), response(200)])
    def get(*args, **kwargs):
        value = next(replies)
        if isinstance(value, Exception):
            raise value
        return value
    monkeypatch.setattr(retrieval.requests, 'get', get)
    t = tracker()
    retrieval.retrieve_publications('query', tracker=t, retry_delay=0)
    assert t.execution['api_calls'] == 2


def test_filters_and_limits(monkeypatch):
    captured = {}
    def get(*args, **kwargs):
        captured.update(kwargs)
        return response()
    monkeypatch.setattr(retrieval.requests, 'get', get)
    retrieval.retrieve_publications('query', max_results=2, min_citations=10, year_from=2020, year_to=2025)
    assert captured['params']['per_page'] == 2
    assert 'cited_by_count:>9' in captured['params']['filter']
    assert 'from_publication_date:2020-01-01' in captured['params']['filter']
    assert 'to_publication_date:2025-12-31' in captured['params']['filter']


def test_invalid_year_range():
    with pytest.raises(ValueError):
        retrieval.retrieve_publications('query', year_from=2025, year_to=2020)
