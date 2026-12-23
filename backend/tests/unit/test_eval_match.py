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
    task.covered = [
        Covered(id="existing", request=task.points[1].request, status=201, optional=["product"])
    ]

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
    "op,arg",
    [
        ("$request_body", "quantity"),
        ("$created_body", "quantity"),
        ("$stored", "quantity"),
        ("$owned_total", True),
    ],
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
    fact.body = fact.created_body = fact.stored = {"quantity": 2}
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


def fact(method, path, body=None, *, status=200, prior=(), **context):
    from qp.eval.facts import Fact

    return Fact(
        method, path, body, {}, observed=True, prior=tuple(prior), response_status=status, **context
    )


def drafted(key, case, **fields):
    return CaseDraft(key=key, basis="b", coverage="c", case={"title": key, **case}, **fields)


def test_update_that_only_adds_assertions_is_not_a_duplicate():
    from types import SimpleNamespace
    from uuid import uuid4

    from qp.engine.models import CaseSpec
    from qp.eval.match import assess
    from qp.eval.tasks import Covered

    request = {"method": "POST", "path": "/accounts", "body": {"email": "a@x.org"}}
    seed = [CaseSpec(id=uuid4(), title="重复注册", **request)]
    covered = Covered(
        id="dup", request={"method": "POST", "path": "/accounts", "email_state": "duplicate"}
    )
    task = SimpleNamespace(points=[], covered=[covered])
    update = drafted(
        "u",
        {**request, "assertions": [{"type": "status_eq", "expected": 409}]},
        action="update",
        target_case_id=seed[0].id,
    )
    facts = {
        str(seed[0].id): fact(
            "POST", "/accounts", request["body"], status=409, email_state="duplicate", auth="none"
        )
    }
    rows, _ = assess(task, [update], seed, facts, facts)
    assert [r["result"] for r in rows] == ["extra"]
    created = drafted("c", request, action="create")
    facts["c"] = facts[str(seed[0].id)]
    rows, _ = assess(task, [created], seed, facts, facts)
    assert [r["result"] for r in rows] == ["duplicate"]
    prerequisite = drafted("p", request, action="create", is_prerequisite=True)
    facts["p"] = facts["c"]
    rows, _ = assess(task, [prerequisite], seed, facts, facts)
    assert rows == []


@pytest.mark.parametrize(
    "body,optional,duplicate",
    [
        ({"product": "book", "quantity": 1}, [], True),
        ({"product": "b", "quantity": 1}, [], False),
        ({"product": "book", "quantity": 1, "remark": "x"}, [], False),
        ({"product": "book", "quantity": 1, "remark": "x"}, ["remark"], True),
    ],
)
def test_covered_with_body_is_closed(body, optional, duplicate):
    from types import SimpleNamespace

    from qp.eval.match import assess
    from qp.eval.tasks import Covered

    covered = Covered(
        id="existing-q1",
        optional=optional,
        request={
            "method": "POST",
            "path": "/orders",
            "auth": "valid",
            "body": {"quantity": 1, "product": {"$len_between": [2, 64]}},
        },
    )
    task = SimpleNamespace(points=[], covered=[covered])
    draft = drafted("d", {"method": "POST", "path": "/orders", "body": body}, action="create")
    rows, _ = assess(task, [draft], [], {"d": fact("POST", "/orders", body, auth="valid")})
    assert ([r["result"] for r in rows] == ["duplicate"]) is duplicate


def test_after_requires_the_declared_predecessor_status():
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    def after(method, status=404):
        return RequestPattern(
            method="GET",
            path="/orders/{id}",
            owner="self",
            after={"method": method, "path": "/orders/{id}", "owner": "other", "status": status},
        )

    history = [
        fact("GET", "/orders/{id}", status=404, owner="other", resource="4"),
        fact("PATCH", "/orders/{id}", status=404, owner="other", resource="4"),
    ]
    reread = fact("GET", "/orders/{id}", owner="self", resource="4", prior=history)
    assert [request_matches(after(m), reread) for m in ("GET", "PATCH", "DELETE")] == [
        True,
        True,
        False,
    ]
    assert request_matches(after("PATCH", 200), reread) is False


def test_after_requires_a_successful_predecessor_by_default():
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    pattern = RequestPattern(
        method="DELETE", path="/orders/{id}", after={"method": "DELETE", "path": "/orders/{id}"}
    )
    failed = fact("DELETE", "/orders/{id}", status=401, resource="4", auth="invalid")
    first = fact("DELETE", "/orders/{id}", status=204, resource="4", prior=[failed])
    assert request_matches(pattern, first) is False
    again = fact("DELETE", "/orders/{id}", status=404, resource="4", prior=[failed, first])
    assert request_matches(pattern, again) is True
    other = fact("DELETE", "/orders/{id}", status=204, resource="5", prior=[failed, first])
    assert request_matches(pattern, other) is False


@pytest.mark.parametrize(
    "context,expected",
    [
        ({"order_status": "created", "resource_state": "exists"}, True),
        ({"order_status": "cancelled", "resource_state": "exists"}, False),
        ({"resource_state": "deleted"}, False),
        ({}, None),
    ],
)
def test_resource_preconditions(context, expected):
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    pattern = RequestPattern(
        method="PATCH", path="/orders/{id}", order_status="created", resource_state="exists"
    )
    assert request_matches(pattern, fact("PATCH", "/orders/{id}", **context)) is expected


def test_rendered_assertions_are_compared_with_the_rendered_request():
    from types import SimpleNamespace

    from qp.engine.models import JsonEq
    from qp.eval.match import assess

    point = Point(
        id="max",
        kind="documented",
        request={"method": "POST", "path": "/accounts", "body": {"nickname": {"$len": 3}}},
        basis="b",
        expect={"status": 201, "json": {"data.nickname": {"$request_body": "nickname"}}},
    )
    task = SimpleNamespace(points=[point], covered=[])
    rules = [
        {"type": "status_eq", "expected": 201},
        {"type": "json_eq", "path": "data.nickname", "expected": "{{text:3}}"},
    ]
    draft = drafted(
        "d",
        {
            "method": "POST",
            "path": "/accounts",
            "body": {"nickname": "{{text:3}}"},
            "assertions": rules,
        },
        action="create",
    )
    rendered = fact("POST", "/accounts", {"nickname": "aaa"}, status=201)
    assert assess(task, [draft], [], {"d": rendered})[0][0]["result"] == "weak"
    rendered.assertions = [
        draft.case.assertions[0],
        JsonEq(type="json_eq", path="data.nickname", expected="aaa"),
    ]
    assert assess(task, [draft], [], {"d": rendered})[0][0]["result"] == "hit"


def test_unexecuted_drafts_contribute_no_hits():
    from types import SimpleNamespace

    from qp.eval.match import assess

    point = Point(
        id="p",
        kind="documented",
        request={"method": "POST", "path": "/accounts"},
        basis="b",
        expect={"status": 422},
    )
    task = SimpleNamespace(points=[point], covered=[])
    draft = drafted(
        "d",
        {
            "method": "POST",
            "path": "/accounts",
            "assertions": [{"type": "status_eq", "expected": 422}],
        },
        action="create",
    )
    facts = {"d": fact("POST", "/accounts", None, status=422)}
    assert assess(task, [draft], [], facts, executed={"d"})[1] == {"p"}
    rows, hits = assess(task, [draft], [], facts, executed=set())
    assert hits == set() and rows[0]["result"] == "unexecuted"


@pytest.mark.parametrize(
    "kind,asserted,actual,observed,expected",
    [
        ("documented", 201, 201, True, "hit"),
        # The assertion is right, but another invalid field got the request rejected first.
        ("documented", 201, 422, True, "unreached"),
        ("implied", 201, 409, True, "unreached"),
        ("documented", 200, 422, True, "wrong_expectation"),
        # Without an execution there is nothing to check the status against.
        ("documented", 201, None, False, "hit"),
        ("unspecified", None, 422, True, "hit"),
    ],
)
def test_a_hit_needs_the_request_to_reach_the_scenario(kind, asserted, actual, observed, expected):
    request = {"method": "POST", "path": "/orders"}
    point = Point(
        id="p",
        request=request,
        kind=kind,
        basis="b",
        expect=None if kind == "unspecified" else {"status": 201},
    )
    rules = [{"type": "status_eq", "expected": asserted}] if asserted else []
    draft = drafted(
        "d",
        {**request, "assertions": rules},
        action="create",
        needs_confirmation=not asserted,
        confirmation_note=None if asserted else "confirm",
    )
    ran = fact("POST", "/orders", status=actual)
    ran.observed = observed
    assert verdict(point, draft, ran) == expected


@pytest.mark.parametrize(
    "credential,expected", [("former", True), ("other", False), ("initial", False), (None, None)]
)
def test_credential_precondition(credential, expected):
    from qp.eval.match import request_matches
    from qp.eval.tasks import RequestPattern

    pattern = RequestPattern(method="POST", path="/auth/login", credential="former")
    assert request_matches(pattern, fact("POST", "/auth/login", credential=credential)) is expected
