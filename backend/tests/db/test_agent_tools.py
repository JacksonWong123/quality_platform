from pathlib import Path
from uuid import uuid4

import pytest
from pydantic_ai import ModelRetry, RunContext
from pydantic_ai.models.test import TestModel as OfflineModel
from pydantic_ai.usage import RunUsage

from qp.agent import tools
from qp.agent.deps import AssistantDeps
from tests.db.test_cli import add_shop

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
async def ctx(invoke, session_factory):
    await add_shop(invoke)
    await invoke("import", ROOT / "cases/order.yaml", "--no-write-back")
    return RunContext(
        deps=AssistantDeps(session_factory=session_factory, module="order", service="shop"),
        model=OfflineModel(),
        usage=RunUsage(),
    )


async def test_read_tools(ctx):
    assert {"name": "order", "count": 12} in await tools.list_modules(ctx)
    cases = await tools.list_cases(ctx, title_contains="订单")
    assert len(cases) > 1
    assert [r["position"] for r in cases] == sorted(r["position"] for r in cases)
    first = (await tools.list_cases(ctx))[1]
    assert first["provides"] == ["token", "account_id"] and first["requires"] == ["run_id"]
    assert "notes" not in first
    assert (await tools.get_case(ctx, first["id"]))["title"] == first["title"]
    assert len(await tools.list_endpoints(ctx)) == 9
    spec = await tools.get_endpoint_spec(ctx, "post", "/orders")
    assert (
        spec["requestBody"]["content"]["application/json"]["schema"]["properties"]["quantity"][
            "maximum"
        ]
        == 99
    )
    with pytest.raises(ModelRetry):
        await tools.get_case(ctx, uuid4())
    with pytest.raises(ModelRetry):
        await tools.list_cases(ctx, module="missing")
    with pytest.raises(ModelRetry):
        await tools.get_endpoint_spec(ctx, "POST", "/missing")


async def test_run_tools(ctx, respx_mock):
    cases = await tools.list_cases(ctx)
    ctx.deps.base_url = "https://override"
    respx_mock.post("https://override/accounts").respond(400, text="界" * 1200)
    result = await tools.run_cases(ctx, "single", case_id=cases[0]["id"])
    assert result["failed_cases"][0]["first_failed_assertion"]["expected"] == 201
    assert "response" not in result["failed_cases"][0]
    detail = await tools.get_run_result(ctx, result["run_id"], cases[0]["id"])
    assert detail["response"]["body_truncated"] and len(detail["response"]["body"].encode()) <= 2048
    with pytest.raises(ModelRetry):
        await tools.get_run_result(ctx, result["run_id"], uuid4())
    with pytest.raises(ModelRetry):
        await tools.run_cases(ctx, "single", case_id=uuid4())
    for _ in range(2):
        await tools.run_cases(ctx, "module", module="account")
    recent = await tools.list_reports(ctx, module="account")
    diff = await tools.compare_reports(ctx, module="account")
    assert diff["b"]["id"] == recent[0]["id"] and diff["a"]["id"] == recent[1]["id"]
