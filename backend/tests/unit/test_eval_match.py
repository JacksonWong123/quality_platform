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


def test_unknown_context_and_duplicate_update():
    from qp.eval.facts import Fact
    from qp.eval.match import assess, request_matches
    from qp.eval.tasks import TASKS, load_tasks

    task = next(t for t in load_tasks(TASKS) if t.id == "order-qty-partial")
    seed = task.seed_cases()
    drafts = task.reference_set(seed).drafts
    draft = drafts[0]
    fact = Fact.literal(draft.case)
    assert request_matches(task.points[0].request, fact) is None
    facts = {str(draft.target_case_id): fact}
    rows, hits = assess(task, [draft], seed, facts)
    assert not hits and [r["result"] for r in rows] == ["unknown"]
    fact.auth = "valid"
    copy = draft.model_copy(update={"action": "create", "target_case_id": None, "key": "copy"})
    facts["copy"] = fact
    rows, hits = assess(task, [draft, copy], seed, facts)
    assert hits == {"repair-q0"}
    assert [(r["draft"], r["result"]) for r in rows] == [
        ("repair-q0", "hit"),
        ("copy", "weak"),
        ("copy", "duplicate"),
    ]
