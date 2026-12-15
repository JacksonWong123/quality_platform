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


def test_hash_iterations(monkeypatch):
    monkeypatch.delenv("SUT_PBKDF2_ITERATIONS", raising=False)
    assert Settings().pbkdf2_iterations == 600_000
    monkeypatch.setenv("SUT_PBKDF2_ITERATIONS", "1000")
    assert create_app().state.pbkdf2_iterations == 1000


async def test_password_hash_survives_iteration_change():
    from sut.security import hash_password, verify_password

    encoded = await hash_password("password", 1000)
    assert await verify_password("password", encoded)
    assert not await verify_password("wrong", encoded)


async def test_legacy_password_hash():
    import hashlib

    from sut.security import verify_password

    salt = bytes.fromhex("0123456789abcdef" * 4)
    digest = hashlib.pbkdf2_hmac("sha256", b"legacy-password", salt, 600_000)
    assert await verify_password("legacy-password", f"{salt.hex()}:{digest.hex()}")
