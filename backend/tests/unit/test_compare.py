from datetime import UTC, datetime

import pytest

from qp.agent.compare import compare
from qp.engine.runner import RunResult, RunSummary


def report(rows, id=1):
    return RunSummary(
        id=id,
        module="order",
        module_id=1,
        status="finished",
        scope="module",
        started_at=datetime.now(UTC),
        base_url="https://shop",
        total=len(rows),
        passed=sum(r.status == "pass" for r in rows),
        failed=sum(r.status == "fail" for r in rows),
        errored=0,
        skipped=sum(r.status == "skip" for r in rows),
        results=rows,
    )


def row(name, status, **values):
    return RunResult(
        run_id=1,
        position=0,
        case_id=name,
        case_snapshot={
            "title": name,
            "method": "GET",
            "path": "/orders",
            "extract": [{"var": "token", "path": "id"}],
        },
        status=status,
        **values,
    )


def test_compare():
    a = report([row("login", "pass"), row("read", "fail"), row("removed", "pass")])
    login = row(
        "login",
        "fail",
        assertion_results=[
            {
                "type": "status_eq",
                "expected": 201,
                "actual": 422,
                "passed": False,
                "message": "mismatch",
            }
        ],
    )
    login.case_snapshot["path"] = "/login"
    b = report([login, row("read", "skip", missing_vars=["token", "other"]), row("new", "pass")], 2)
    diff = compare(a, b)
    assert diff.pass_rate_delta == pytest.approx(-1 / 3)
    assert diff.changed[0].failed_assertions[0].actual == 422
    assert [r.case_id for r in diff.still_failing] == ["read"]
    assert [r.title for r in diff.modified] == ["login"]
    assert [r.title for r in diff.added] == ["new"] and [r.title for r in diff.removed] == [
        "removed"
    ]
    assert {root.variable: root.provider_status for root in diff.skip_roots} == {
        "token": "fail",
        "other": None,
    }


def test_identity_and_module_guard():
    a = report([row("same", "pass")])
    diff = compare(a, a)
    assert diff.pass_rate_delta == 0 and not any(
        (diff.added, diff.removed, diff.changed, diff.modified, diff.skip_roots, diff.still_failing)
    )
    with pytest.raises(ValueError):
        compare(a, a.model_copy(update={"module_id": 2}))


def test_snapshot_json_type_changes():
    first = row("typed", "pass")
    second = row("typed", "pass")
    first.case_snapshot["body"] = {"v": True}
    second.case_snapshot["body"] = {"v": 1}
    assert [c.title for c in compare(report([first]), report([second])).modified] == ["typed"]
