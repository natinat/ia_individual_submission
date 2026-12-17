"""Python version guard in agent/__init__.py (R-010)."""
import sys
from collections import namedtuple

import pytest

import agent

# A stand-in with the fields the guard reads; sys.version_info itself cannot be
# constructed, and the guard only relies on indexing.
VersionInfo = namedtuple("VersionInfo", "major minor micro releaselevel serial")


def test_old_python_raises_clear_error(monkeypatch):
    monkeypatch.setattr(sys, "version_info", VersionInfo(3, 9, 6, "final", 0))
    with pytest.raises(RuntimeError) as error:
        agent._check_python_version()
    message = str(error.value)
    assert "requires Python 3.10 or newer" in message
    assert "Python 3.9.6" in message
    assert "python3.12 -m venv .venv" in message


@pytest.mark.parametrize("version", [(3, 10, 0), (3, 12, 16), (4, 0, 0)])
def test_supported_python_passes(monkeypatch, version):
    monkeypatch.setattr(sys, "version_info", VersionInfo(*version, "final", 0))
    agent._check_python_version()


def test_minimum_is_3_10():
    assert agent.MIN_PYTHON == (3, 10)
