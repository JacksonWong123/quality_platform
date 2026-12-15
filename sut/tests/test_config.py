import pytest

from sut import bugs
from sut.config import Settings
from sut.main import create_app


def test_parse_bugs(monkeypatch):
    assert bugs.parse_bugs(" , ") == set()
    assert bugs.parse_bugs(" reject_99, reject_99 ,") == {"reject_99"}
    monkeypatch.setattr(bugs, "KNOWN_BUGS", frozenset({"reject_99", "another"}))
    assert bugs.parse_bugs("another, reject_99") == {"another", "reject_99"}


def test_bug_settings(monkeypatch):
    monkeypatch.setenv("SUT_BUGS", " reject_99 ")
    assert create_app().state.bugs == {"reject_99"}
    with pytest.raises(ValueError, match="typo"):
        create_app(Settings(bugs="reject_99,typo"))
