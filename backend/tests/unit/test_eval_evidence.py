from qp.engine.models import CaseSpec
from qp.eval.evidence import evidence_for, grouped
from qp.eval.tasks import EvalTask

TASK = EvalTask.model_validate(
    {
        "id": "t",
        "module": "account",
        "seed": "seed.yaml",
        "instruction": "补测",
        "points": [
            {
                "id": "deleted-login",
                "kind": "implied",
                "request": {"method": "POST", "path": "/auth/login", "email_state": "deleted"},
                "basis": "已删除账号的凭据应失效",
                "expect": {"status": 401, "json": {"error.code": "invalid_credentials"}},
            }
        ],
        "covered": [{"id": "exact-duplicate", "request": {"method": "POST", "path": "/accounts"}}],
        "reference": [{}],
    }
)
REGISTER = {
    "title": "注册",
    "method": "POST",
    "path": "/accounts",
    "body": {"email": "a@example.org"},
    "assertions": [{"type": "status_eq", "expected": 201}],
}
DRAFTS = [
    {
        "key": "probe",
        "action": "create",
        "case": {
            "title": "删除后登录",
            "method": "POST",
            "path": "/auth/login",
            "body_type": "json",
            "body": {},
            "assertions": [],
        },
        "coverage": "删除后登录",
        "needs_confirmation": True,
        "confirmation_note": "文档未写",
    },
    {
        "key": "again",
        "action": "create",
        "case": {
            "title": "再次删除",
            "method": "DELETE",
            "path": "/accounts/{id}",
            "path_params": {"id": "{{account_id}}"},
            "assertions": [
                {"type": "status_eq", "expected": 204},
                {"type": "json_eq", "path": "error.code", "expected": "invalid_token"},
                {"type": "json_exists", "path": "error.message"},
            ],
        },
        "coverage": "再次删除",
    },
    {
        "key": "setup",
        "action": "create",
        "case": {"title": "前置登录", "method": "POST", "path": "/auth/login"},
        "coverage": "前置",
        "is_prerequisite": True,
    },
    {"key": "dup", "action": "create", "case": REGISTER | {"title": "重复"}, "coverage": "重复"},
]
SEED = [CaseSpec.model_validate(REGISTER)]


def issue(event, key):
    return {"id": f"t-r1/{event}/{key}", "event": event, "key": key, "basis": "b"}


SAMPLE = {
    "id": "t-r1",
    "error": None,
    "error_stage": None,
    "draft_status": {"probe": "pass", "again": "fail", "dup": "pass"},
    "case_ids": {"again": "c-again"},
    "clean_errors": {
        "c-again": {
            "missing_vars": [],
            "error": None,
            "failed_assertions": ["status_eq  expected=204 actual=401"],
        }
    },
    "recheck_errors": {},
    "issues": [
        issue("miss", "deleted-login"),
        issue("fail", "again"),
        issue("weak", "probe/deleted-login"),
        issue("duplicate", "dup/exact-duplicate"),
    ],
}


def evidence(index):
    return evidence_for(SAMPLE, SAMPLE["issues"][index], TASK, DRAFTS, SEED)


def test_miss_lists_point_and_same_endpoint_drafts():
    found = evidence(0)
    assert found["point"] == {
        "request": "POST /auth/login email_state=deleted",
        "kind": "implied",
        "expect": 'status=401, error.code="invalid_credentials"',
    }
    assert found["candidates"] == ["probe: 删除后登录 (待确认)"]
    assert "drafts" not in found
    assert found["related"] == ["t-r1/weak/probe/deleted-login"]


def test_named_draft_errors_and_related():
    weak = evidence(2)
    assert [d["key"] for d in weak["drafts"]] == ["probe"]
    assert weak["related"] == ["t-r1/miss/deleted-login"]
    fail = evidence(1)
    (draft,) = fail["drafts"]
    assert draft["request"] == "DELETE /accounts/{id}"
    assert draft["asserts"] == [
        "status_eq 204",
        'json_eq error.code="invalid_token"',
        "json_exists error.message",
    ]
    assert draft["status"] == "fail"
    assert draft["errors"] == ["status_eq  expected=204 actual=401"]
    assert "point" not in fail and "related" not in fail


def test_duplicate_lists_covered_point_or_seed():
    found = evidence(3)
    assert found["point"] == {"request": "POST /accounts", "kind": "covered"}
    assert "seed" not in found
    by_seed = evidence_for(SAMPLE, issue("duplicate", "dup/-"), TASK, DRAFTS, SEED)
    assert "point" not in by_seed
    (seed,) = by_seed["seed"]
    assert seed["title"] == "注册" and seed["asserts"] == ["status_eq 201"]


def test_generation_and_broken_issues():
    sample = SAMPLE | {
        "error": "boom",
        "error_stage": "generation",
        "broken": ["c-seed"],
        "clean_errors": {"c-seed": {"title": "旧用例", "missing_vars": ["token"]}},
    }
    assert evidence_for(sample, issue("generation", "generation"), TASK, [], SEED) == {}
    broken = evidence_for(sample, issue("broken", "c-seed"), TASK, [], SEED)
    assert broken == {"errors": ["缺少变量 token"]}


def test_grouped_keeps_related_issues_adjacent():
    ids = [i["id"] for i in grouped(SAMPLE)]
    assert ids == [
        "t-r1/miss/deleted-login",
        "t-r1/weak/probe/deleted-login",
        "t-r1/fail/again",
        "t-r1/duplicate/dup/exact-duplicate",
    ]


def test_point_outcome_affected_drafts_and_owner():
    from types import SimpleNamespace

    from qp.eval.evidence import evidence_for

    task = SimpleNamespace(points=[], covered=[])
    sample = {
        "id": "t-r1",
        "issues": [],
        "matches": [
            {"draft": "x", "point": "p", "result": "hedged"},
            {"draft": "y", "point": "q", "result": "hit"},
        ],
    }
    miss = {"id": "t-r1/miss/p", "event": "miss", "outcome": "insufficient", "detail": "hedged"}
    found = evidence_for(sample, miss, task, [], [])
    assert found == {"outcome": "断言不足（只标了待确认）", "results": ["x: hedged"]}
    skip = {"id": "t-r1/skip/d", "event": "skip", "affected": ["e", "f"]}
    assert evidence_for(sample, skip, task, [], [])["affected"] == ["e", "f"]
    failure = {
        "id": "t-r1/generation_error/generation",
        "event": "generation_error",
        "owner": "framework",
    }
    assert (
        evidence_for(
            sample | {"error": "x", "error_stage": "generation_error"}, failure, task, [], []
        )["owner"]
        == "框架"
    )
