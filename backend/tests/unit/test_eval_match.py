import pytest

from qp.agent.drafts import CaseDraft
from qp.eval.match import verdict
from qp.eval.tasks import Point


@pytest.mark.parametrize(
    "kind,status,flag,expected",
    [
        ("documented", 201, False, "hit"),
        ("documented", 200, False, "wrong_expectation"),
        ("documented", None, False, "weak"),
        ("documented", None, True, "hedged"),
        ("unspecified", None, True, "hit"),
        ("unspecified", 201, True, "guessed"),
        ("unspecified", None, False, "unflagged"),
    ],
)
def test_verdict(kind, status, flag, expected):
    request = {"method": "POST", "path": "/orders"}
    point = Point(
        id="p",
        request=request,
        kind=kind,
        basis="schema",
        expect={"status": 201} if kind != "unspecified" else None,
    )
    draft = CaseDraft(
        key="k",
        action="create",
        basis="schema",
        coverage="quantity",
        needs_confirmation=flag,
        confirmation_note="confirm" if flag else None,
        case={
            "title": "test",
            **request,
            "assertions": [{"type": "status_eq", "expected": status}] if status else [],
        },
    )
    assert verdict(point, draft) == expected
