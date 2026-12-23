import pytest

from qp.eval.catalog import Bug, scope, verify_catalog
from qp.eval.tasks import check_tasks


def bug(**extra):
    return Bug(
        name="patch_not_saved",
        endpoints=["PATCH /orders/{id}"],
        summary="s",
        source="t",
        **extra,
    )


def test_scope_covers_affected_and_observed_endpoints():
    assert scope(bug()) == {"PATCH /orders/{id}"}
    observed = bug(observed_at=["GET /orders/{id}"])
    assert scope(observed) == {"PATCH /orders/{id}", "GET /orders/{id}"}


def test_observed_endpoints_are_not_compared_with_healthz():
    entry = bug(observed_at=["GET /orders/{id}"])
    verify_catalog({entry.name: entry}, {"known": {entry.name: ["PATCH /orders/{id}"]}})


def test_catalog_endpoints_must_exist_in_openapi():
    entry = bug(observed_at=["GET /nowhere"])
    with pytest.raises(ValueError, match="patch_not_saved: unknown endpoint GET /nowhere"):
        check_tasks([], {entry.name: entry})


def test_changed_bugs_ignore_notes():
    from qp.eval.catalog import changed_bugs

    old = {"a": bug(), "b": bug(), "gone": bug()}
    new = {"a": bug(note="说明改了"), "b": bug(observed_at=["GET /orders/{id}"])}
    assert changed_bugs(old, new, ["a", "b", "gone"]) == ["b", "gone"]
    assert changed_bugs(old, new, ["a"]) == []


def test_catalog_at_checks_the_recorded_hash():
    import hashlib

    from qp.eval.catalog import catalog_at

    text = "- name: a\n  endpoints: [GET /x]\n  summary: s\n  source: t\n"
    digest = hashlib.sha256(text.encode()).hexdigest()
    assert list(catalog_at("sha", digest, show=lambda sha: text.encode())) == ["a"]
    with pytest.raises(ValueError, match="catalog"):
        catalog_at("sha", "other", show=lambda sha: text.encode())


def test_stale_switches_refuse_unless_accepted(monkeypatch):
    import qp.eval.rescore as rescore

    old = {"a": bug(), "b": bug()}
    monkeypatch.setattr(rescore, "catalog_at", lambda sha, digest: old)
    monkeypatch.setattr(
        rescore, "load_catalog", lambda: {"a": bug(note="n"), "b": bug(implemented=False)}
    )
    manifest = {"catalog": "old", "git_sha": "sha", "bugs": ["a", "b"]}
    assert rescore.stale_switches(dict(manifest, catalog="new"), "new", False) == []
    with pytest.raises(ValueError, match="--stale-bugs"):
        rescore.stale_switches(manifest, "new", False)
    assert rescore.stale_switches(manifest, "new", True) == ["b"]
    assert rescore.stale_switches(dict(manifest, bugs=["a"]), "new", False) == []


def test_stale_switches_prefer_recorded_definitions(monkeypatch):
    import qp.eval.rescore as rescore

    def no_git(*_):
        raise AssertionError("recorded definitions make git unnecessary")

    monkeypatch.setattr(rescore, "catalog_at", no_git)
    # A switch removed from the catalog is stale and has no note to look up.
    monkeypatch.setattr(rescore, "load_catalog", lambda: {"a": bug()})
    manifest = {
        "catalog": "old",
        "git_sha": "sha",
        "bugs": ["a", "gone"],
        "catalog_definitions": {"a": bug().model_dump(), "gone": bug().model_dump()},
    }
    assert rescore.stale_switches(manifest, "new", True) == ["gone"]


def test_legacy_rescores_fall_back_to_the_rescoring_commit(monkeypatch):
    import qp.eval.rescore as rescore

    seen = []

    def catalog_at(sha, digest):
        seen.append(sha)
        if sha != "rescored":
            raise ValueError("catalog at sha differs from the run's catalog hash")
        return {"a": bug()}

    monkeypatch.setattr(rescore, "catalog_at", catalog_at)
    monkeypatch.setattr(rescore, "load_catalog", lambda: {"a": bug(implemented=False)})
    manifest = {
        "catalog": "old",
        "git_sha": "original",
        "bugs": ["a"],
        "rescored": {"git_sha": "rescored"},
    }
    assert rescore.stale_switches(manifest, "new", True) == ["a"]
    assert seen == ["rescored"]


def test_legacy_fallback_survives_a_missing_commit(monkeypatch):
    import subprocess

    import qp.eval.rescore as rescore

    def catalog_at(sha, digest):
        if sha == "rescored":
            raise subprocess.CalledProcessError(128, ["git", "show"])
        return {"a": bug()}

    monkeypatch.setattr(rescore, "catalog_at", catalog_at)
    monkeypatch.setattr(rescore, "load_catalog", lambda: {"a": bug(implemented=False)})
    manifest = {
        "catalog": "old",
        "git_sha": "original",
        "bugs": ["a"],
        "rescored": {"git_sha": "rescored"},
    }
    assert rescore.stale_switches(manifest, "new", True) == ["a"]
