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


def test_covered_status_and_point_precedence():
    from qp.eval.facts import Fact
    from qp.eval.match import assess
    from qp.eval.tasks import TASKS, Covered, load_tasks

    task = next(t for t in load_tasks(TASKS) if t.id == "order-qty-partial")
    draft = task.reference_set(task.seed_cases()).drafts[1]
    fact = Fact.literal(draft.case)
    fact.auth = "valid"
    task.covered = [Covered(id="existing", request=task.points[1].request, status=201)]

    def results():
        return [r["result"] for r in assess(task, [draft], [], {draft.key: fact})[0]]

    assert results() == ["hit"]
    task.points = []
    assert results() == ["duplicate"]
    task.covered[0].status = 422
    assert results() == ["extra"]
    draft.case.assertions.clear()
    assert results() == ["duplicate"]


def test_duplicate_requires_same_write_history():
    from qp.eval.facts import Fact
    from qp.eval.match import assess
    from qp.eval.tasks import TASKS, load_tasks

    task = next(t for t in load_tasks(TASKS) if t.id == "order-qty-partial")
    seed = task.seed_cases()
    draft = task.reference_set(seed).drafts[0]
    old = Fact.literal(draft.case)
    seed_facts = {str(draft.target_case_id): old}
    draft = draft.model_copy(update={"action": "create", "target_case_id": None})
    fact = Fact.literal(draft.case)
    task.points = []

    def result():
        return assess(task, [draft], seed, {draft.key: fact}, seed_facts)[0][0]["result"]

    fact.prior = (Fact("PATCH", "/orders/{id}", {}, {}, response_status=403),)
    assert result() == "extra"
    old.prior = (*fact.prior, Fact("POST", "/accounts", {}, {}))
    assert result() == "duplicate"


@pytest.mark.parametrize(
    "op,arg", [("$request_body", "quantity"), ("$created_body", "quantity"), ("$owned_total", True)]
)
def test_dynamic_expected_value(op, arg):
    from qp.eval.facts import Fact

    request = {"method": "GET", "path": "/orders"}
    point = Point(
        id="p",
        request=request,
        kind="documented",
        basis="b",
        expect={"status": 200, "json": {"data.n": {op: arg}}},
    )
    draft = CaseDraft(
        key="k",
        action="create",
        basis="b",
        coverage="c",
        case={
            "title": "t",
            **request,
            "assertions": [
                {"type": "status_eq", "expected": 200},
                {"type": "json_eq", "path": "data.n", "expected": 2},
            ],
        },
    )
    fact = Fact("GET", "/orders", None, {})
    assert verdict(point, draft, fact) == "unknown"
    fact.body = fact.created_body = {"quantity": 2}
    fact.owned_total = 2
    assert verdict(point, draft, fact) == "hit"
    draft.case.assertions[1].expected = 1
    assert verdict(point, draft, fact) == "weak"


@pytest.mark.parametrize(
    "rules,expected",
    [
        ([("json_exists", "error.code"), ("json_not_exists", "data.id")], "hit"),
        ([("json_exists", "error")], "hit"),
        ([("json_exists", "error.details[0]")], "hit"),
        ([("json_exists", "data.id")], "guessed"),
        ([("json_exists", "errors.code")], "guessed"),
        ([("json_eq", "error.code")], "guessed"),
    ],
)
def test_unspecified_allow_path(rules, expected):
    request = {"method": "GET", "path": "/orders/{id}"}
    point = Point(
        id="p",
        request=request,
        kind="unspecified",
        basis="schema",
        allow=["json_not_exists", {"type": "json_exists", "path": "error"}],
    )
    assertions = [
        {"type": t, "path": p, **({"expected": "x"} if t == "json_eq" else {})} for t, p in rules
    ]
    draft = CaseDraft(
        key="k",
        action="create",
        basis="schema",
        coverage="cross account",
        needs_confirmation=True,
        confirmation_note="confirm",
        case={"title": "test", **request, "path_params": {"id": "1"}, "assertions": assertions},
    )
    assert verdict(point, draft) == expected
