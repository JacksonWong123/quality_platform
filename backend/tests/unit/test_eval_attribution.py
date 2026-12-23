from types import SimpleNamespace

import pytest

from qp.eval.attribution import (
    category_name,
    classify,
    failure_owner,
    issues_for,
    point_outcomes,
    skip_roots,
)


def point(pid="p", kind="documented"):
    request = SimpleNamespace(method="POST", path="/orders")
    return SimpleNamespace(id=pid, kind=kind, basis=f"basis {pid}", request=request)


def sample(**changes):
    row = {
        "id": "t-r1",
        "tools": [],
        "error": None,
        "error_stage": None,
        "hits": [],
        "outcomes": {},
        "matches": [],
        "draft_status": {},
        "case_ids": {},
        "clean_errors": {},
        "broken": [],
        "unrepeatable": [],
        "recheck_errors": {},
        "skip_roots": {},
    }
    return row | changes


@pytest.mark.parametrize(
    "event,kind,tools,detail,category",
    [
        ("undrafted", "implied", [], None, "未想到隐含场景"),
        ("undrafted", "documented", ["get_endpoint_spec(POST /orders)"], None, "没用好上下文"),
        ("undrafted", "documented", ["get_endpoint_spec(GET /orders)"], None, "框架或工具问题"),
        ("insufficient", "implied", [], "hedged", "过度保守"),
        ("insufficient", "documented", [], "weak", "没用好上下文"),
        ("insufficient", "documented", [], "unreached", "用例写错"),
        ("unflagged", "unspecified", [], None, "没用好上下文"),
        ("wrong", "documented", [], None, "编造预期"),
        ("unknown", "documented", [], None, "评测规则误判"),
        ("unexecuted", "documented", [], None, "用例写错"),
        ("duplicate", None, ["list_cases"], None, "没用好上下文"),
        ("guessed", None, [], None, "编造预期"),
        ("fail", None, [], None, "编造预期"),
        ("skip", None, [], None, "用例写错"),
        ("unrepeatable", None, [], None, "用例写错"),
    ],
)
def test_preclassification(event, kind, tools, detail, category):
    assert classify(event, sample(tools=tools), point(kind=kind), detail) == category


@pytest.mark.parametrize(
    "error,stage,owner",
    [
        (None, None, None),
        ("GenerationFailure: UnexpectedModelBehavior: retries", "generation_error", "model"),
        ("GenerationFailure: UsageLimitExceeded: limit", "generation_error", "model"),
        ("GenerationFailure: TypeError: not serializable", "generation_error", "framework"),
        ("ValueError: anchor", "apply_error", "model"),
        ("RuntimeError: database", "apply_error", "framework"),
    ],
)
def test_failure_owner(error, stage, owner):
    assert failure_owner(error, stage) == owner


def test_legacy_categories_map_to_the_two_level_scheme():
    assert category_name("文档未说明") == "未想到隐含场景"
    assert category_name("依赖准备错误") == "用例写错"
    assert category_name("过度保守") == "过度保守"


def test_point_outcome_is_the_best_across_drafts():
    task = SimpleNamespace(points=[point("a"), point("b"), point("c"), point("d")])
    matches = [
        {"draft": "x", "point": "a", "result": "weak"},
        {"draft": "y", "point": "a", "result": "hit"},
        {"draft": "x", "point": "b", "result": "weak"},
        {"draft": "z", "point": "b", "result": "wrong_expectation"},
        {"draft": "x", "point": "c", "result": "weak"},
        {"draft": "x", "point": None, "result": "duplicate"},
    ]
    outcomes = point_outcomes(task, matches, {"a"}, {"x"})
    assert outcomes == {
        "a": {"outcome": "hit", "detail": None},
        "b": {"outcome": "wrong", "detail": None},
        "c": {"outcome": "insufficient", "detail": "hedged"},
        "d": {"outcome": "undrafted", "detail": None},
    }
    assert point_outcomes(task, matches, {"a"}, set())["c"]["detail"] == "weak"
    # Closest to a hit: the assertion was right and only the request was wrong.
    unreached = [*matches, {"draft": "w", "point": "c", "result": "unreached"}]
    assert point_outcomes(task, unreached, {"a"}, {"x"})["c"] == {
        "outcome": "insufficient",
        "detail": "unreached",
    }
    unknown = [{"draft": "s", "point": "d", "result": "unknown"}]
    assert point_outcomes(task, unknown, set(), set())["d"]["outcome"] == "unknown"
    skipped = [{"draft": "s", "point": "d", "result": "unexecuted"}]
    assert point_outcomes(task, skipped, set(), set())["d"]["outcome"] == "unexecuted"


def test_one_issue_per_point_and_guesses_only_where_the_point_is_hit():
    task = SimpleNamespace(points=[point("a"), point("u", "unspecified")])
    row = sample(
        hits=["u"],
        outcomes={
            "a": {"outcome": "insufficient", "detail": "weak"},
            "u": {"outcome": "hit", "detail": None},
        },
        matches=[
            {"draft": "x", "point": "a", "result": "weak", "basis": "b"},
            {"draft": "y", "point": "a", "result": "weak", "basis": "b"},
            {"draft": "x", "point": "u", "result": "guessed", "basis": "u"},
            {"draft": "y", "point": "u", "result": "hit", "basis": "u"},
        ],
    )
    issues = {i["id"]: i for i in issues_for(row, task)}
    assert set(issues) == {"t-r1/miss/a", "t-r1/guessed/x/u"}
    assert issues["t-r1/miss/a"]["outcome"] == "insufficient"
    assert issues["t-r1/miss/a"]["category"] == "没用好上下文"


def test_generation_failure_is_a_single_issue():
    task = SimpleNamespace(points=[point("a"), point("b")])
    row = sample(error="GenerationFailure: TypeError: x", error_stage="generation_error")
    (issue,) = issues_for(row, task)
    assert issue["id"] == "t-r1/generation_error/generation"
    assert (issue["owner"], issue["category"]) == ("framework", "框架或工具问题")


def test_skips_are_merged_under_their_root_cause():
    extracts = {"create": ["order_id", "status"], "read": [], "patch": ["patched"], "check": []}
    status = {"create": "skip", "read": "skip", "patch": "skip", "check": "skip"}
    ids = {k: f"id-{k}" for k in status}
    errors = {
        "id-create": {"missing_vars": ["status"]},
        "id-read": {"missing_vars": ["order_id"]},
        "id-patch": {"missing_vars": ["order_id"]},
        "id-check": {"missing_vars": ["patched"]},
    }
    roots = skip_roots(extracts, status, errors, ids)
    assert roots == {"read": "create", "patch": "create", "check": "create"}
    task = SimpleNamespace(points=[])
    row = sample(draft_status=status, case_ids=ids, clean_errors=errors, skip_roots=roots)
    (issue,) = issues_for(row, task)
    assert issue["id"] == "t-r1/skip/create"
    assert issue["affected"] == ["check", "patch", "read"]
    assert issue["basis"] == "缺少变量 status"


def test_unrepeatable_cases_are_reported_with_recheck_evidence():
    task = SimpleNamespace(points=[])
    row = sample(
        draft_status={"fixed": "pass"},
        case_ids={"fixed": "draft-id"},
        unrepeatable=["draft-id", "seed-id"],
        recheck_errors={
            "draft-id": {"failed_assertions": ["status 409 != 201"], "missing_vars": []},
            "seed-id": {"failed_assertions": [], "missing_vars": ["order_id"]},
        },
    )
    issues = {i["id"]: i for i in issues_for(row, task)}
    draft = issues["t-r1/unrepeatable/fixed"]
    assert (draft["category"], draft["basis"]) == ("用例写错", "status 409 != 201")
    assert issues["t-r1/unrepeatable/seed-id"]["basis"] == "缺少变量 order_id"
