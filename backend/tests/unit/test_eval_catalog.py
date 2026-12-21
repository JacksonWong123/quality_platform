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
