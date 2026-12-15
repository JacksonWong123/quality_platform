import pytest

from qp.eval.attribution import classify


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
        ("generation_error", None, [], "草稿结构错误"),
    ],
)
def test_preclassification(event, kind, tools, category):
    assert classify(event, kind, tools, "POST /orders") == category
