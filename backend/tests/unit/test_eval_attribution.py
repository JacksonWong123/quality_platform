from types import SimpleNamespace

import pytest

from qp.eval.attribution import classify, issues_for


@pytest.mark.parametrize(
    "event,kind,tools,category",
    [
        ("miss", "implied", [], "文档未说明"),
        ("miss", "documented", ["get_endpoint_spec(POST /orders)"], "未遵循上下文"),
        ("miss", "documented", ["get_endpoint_spec(GET /orders)"], "工具上下文不全"),
        ("duplicate", None, ["list_cases"], "未遵循上下文"),
        ("hedged", None, [], "未遵循上下文"),
        ("guessed", None, [], "模型编造预期"),
        ("skip", None, [], "依赖准备错误"),
        ("unrepeatable", None, [], "依赖准备错误"),
        ("generation_error", None, [], "草稿结构错误"),
    ],
)
def test_preclassification(event, kind, tools, category):
    assert classify(event, kind, tools, "POST /orders") == category


def test_unrepeatable_cases_are_reported_with_recheck_evidence():
    task = SimpleNamespace(points=[])
    sample = {
        "id": "t-r1",
        "tools": [],
        "error": None,
        "hits": [],
        "matches": [],
        "draft_status": {"fixed": "pass"},
        "case_ids": {"fixed": "draft-id"},
        "clean_errors": {},
        "broken": [],
        "unrepeatable": ["draft-id", "seed-id"],
        "recheck_errors": {
            "draft-id": {"failed_assertions": ["status 409 != 201"], "missing_vars": []},
            "seed-id": {"failed_assertions": [], "missing_vars": ["order_id"]},
        },
    }
    issues = {i["id"]: i for i in issues_for(sample, task)}
    draft = issues["t-r1/unrepeatable/fixed"]
    assert (draft["category"], draft["basis"]) == ("依赖准备错误", "status 409 != 201")
    assert issues["t-r1/unrepeatable/seed-id"]["basis"] == "缺少变量 order_id"
