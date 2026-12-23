from uuid import uuid4

import pytest
from pydantic import ValidationError

from qp.agent.drafts import CaseDraft, DraftSet, plan_order, validate_drafts
from qp.engine.models import CaseSpec


def draft(key="d1", **changes):
    return CaseDraft.model_validate(
        {
            "key": key,
            "action": "create",
            "coverage": "query",
            "basis": "GET /orders",
            "case": {"title": key, "method": "GET", "path": "/orders"},
            **changes,
        }
    )


def batch(*drafts):
    return DraftSet(summary="order", covered=[], drafts=list(drafts))


@pytest.mark.parametrize(
    "changes",
    [
        {"action": "update"},
        {"target_case_id": uuid4()},
        {"action": "update", "target_case_id": uuid4(), "insert_after": "d2"},
        {"case": {"id": uuid4(), "title": "x", "method": "GET", "path": "/orders"}},
        {"needs_confirmation": True},
    ],
)
def test_constraints(changes):
    with pytest.raises(ValidationError):
        draft(**changes)


def test_order():
    drafts = [
        draft("a", insert_after="one"),
        draft("b", insert_after="a"),
        draft("c", insert_after="one"),
        draft("d"),
    ]
    assert plan_order(["one", "two"], drafts, None) == ["one", "a", "b", "c", "two", "d"]
    assert plan_order(["one", "two"], drafts, ["b", "c"]) == ["one", "b", "c", "two"]
    for invalid in (
        [draft(insert_after="unknown")],
        [draft("a", insert_after="b"), draft("b")],
        [draft("a", insert_after="b"), draft("b", insert_after="a")],
    ):
        with pytest.raises(ValueError):
            plan_order([], invalid, None)


def test_errors():
    for drafts, endpoints in [
        ([draft(), draft()], {("GET", "/orders")}),
        ([draft(action="update", target_case_id=uuid4())], {("GET", "/orders")}),
        ([draft(insert_after="later")], {("GET", "/orders")}),
        ([draft()], set()),
    ]:
        assert validate_drafts(batch(*drafts), [], endpoints)[0]


def test_warnings_respect_final_order():
    first = CaseSpec(
        id=uuid4(),
        title="first",
        method="GET",
        path="/orders",
        extract=[{"var": "id", "path": "id"}],
    )
    later = CaseSpec(
        id=uuid4(), title="later", method="GET", path="/orders", query={"id": "{{id}}"}
    )
    new = draft("new", insert_after=str(first.id), case=first.model_dump(exclude={"id"}))
    consumer = draft(
        "use",
        insert_after="new",
        case={
            "title": "consumer",
            "method": "GET",
            "path": "/orders",
            "query": {"ids": ["{{id}}", "{{missing}}"]},
        },
    )
    errors, warnings = validate_drafts(batch(new, consumer), [first, later], {("GET", "/orders")})
    assert not errors
    assert len(warnings) == 3
    assert all(any(term in w for w in warnings) for term in ("重复", "missing", "覆盖"))


def test_long_literal_errors_only_cover_inputs_and_expected_values():
    from qp.agent.drafts import long_literal_errors

    case = {
        "title": "t" * 200,
        "method": "POST",
        "path": "/orders",
        "notes": "n" * 300,
        "headers": {"X": "h" * 99},
        "body": {"ok": "{{text:300}}", "mixed": "x" * 100 + "{{run_id}}", "short": "y" * 99},
        "assertions": [{"type": "json_eq", "path": "data.r", "expected": ["z" * 120]}],
    }
    drafts = batch(draft(case=case, basis="b" * 300, confirmation_note=None))
    errors = long_literal_errors(drafts)
    assert [e.split(" ")[0] for e in errors] == [
        "d1.case.body.mixed",
        "d1.case.assertions[0].expected[0]",
    ]
    short = batch(
        draft(case={**case, "headers": {}, "body": {"email": "{{email:7}}"}, "assertions": []})
    )
    assert long_literal_errors(short) == [
        "d1.case.body.email 的 {{email:7}} 超出范围，N 须在 18–320"
    ]
    malformed = batch(
        draft(case={**case, "headers": {}, "body": {"r": "x{{text:-1}}"}, "assertions": []})
    )
    assert long_literal_errors(malformed) == [
        "d1.case.body.r 的 {{text:-1}} 写法不对，应为 {{text:N}} 或 {{email:N}}，N 为正整数"
    ]
    unclosed = batch(
        draft(case={**case, "headers": {}, "body": {"r": "{{text:32}"}, "assertions": []})
    )
    assert long_literal_errors(unclosed) == [
        "d1.case.body.r 的 {{text:32} 写法不对，应为 {{text:N}} 或 {{email:N}}，N 为正整数"
    ]
