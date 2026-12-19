"""Keep the test suite offline, including SDK transport regression tests."""
import os
import socket

import pytest

# Some production modules construct SDK clients during collection.
os.environ['OPENAI_API_KEY'] = 'offline-test-key'


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError('Network access blocked by the offline test suite')

    for name in ('connect', 'connect_ex'):
        monkeypatch.setattr(socket.socket, name, blocked)
    monkeypatch.setattr(socket, 'create_connection', blocked)
    monkeypatch.setattr(socket, 'getaddrinfo', blocked)
    monkeypatch.delenv('OPENALEX_API_KEY', raising=False)


@pytest.fixture(autouse=True)
def offline_crossref(monkeypatch, tmp_path):
    """Crossref is always mocked (ADR-004): every lookup gets a 404 unless a test
    installs its own responder, and the cache lives in the test's tmp_path."""
    from agent import crossref

    calls = []

    def not_found(url, *, params, headers, timeout):
        calls.append({'url': url, 'params': params, 'headers': headers, 'timeout': timeout})
        return 404, {}, None

    monkeypatch.setattr(crossref, '_http_get', not_found)
    monkeypatch.setattr(crossref, 'CACHE_DIR', tmp_path / 'crossref-cache')
    monkeypatch.delenv('CROSSREF_MAILTO', raising=False)
    return calls
