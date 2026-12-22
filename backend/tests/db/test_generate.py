import json

import pytest
from pydantic_ai import UsageLimitExceeded
from pydantic_ai.messages import ModelMessagesTypeAdapter

from qp.agent.deps import GenerationContext
from qp.agent.generate import generate_drafts
from tests.agent_helpers import script
from tests.db.test_cli import add_shop
from tests.unit.test_drafts import batch, draft


def steps(*outputs):
    return [
        ("list_cases", {}),
        ("get_endpoint_spec", {"method": "GET", "path": "/orders"}),
        *outputs,
    ]


async def test_generation(invoke, session_factory):
    await add_shop(invoke)
    bad = batch(draft(insert_after="missing"))
    good = batch(
        draft(
            case={
                "title": "missing token",
                "method": "GET",
                "path": "/orders",
                "headers": {"X": "{{token}}"},
            }
        )
    )
    model, seen = script(steps(bad.model_dump(mode="json"), good.model_dump(mode="json")))
    result = await generate_drafts(
        GenerationContext(session_factory=session_factory, module="order"),
        "补测",
        model=model,
        previous=bad,
        feedback="改锚点",
    )
    assert result.drafts == good and "token" in result.warnings[0]
    assert any(p.outcome == "retried" and "missing" in str(p.content) for p in seen)
    assert result.usage.requests == 4
    trace = ModelMessagesTypeAdapter.dump_json(result.messages).decode()
    assert "get_endpoint_spec" in trace and "改锚点" in trace


async def test_generator_tool_boundaries(invoke, session_factory):
    await add_shop(invoke)
    ctx = GenerationContext(session_factory=session_factory, module="order")
    model, seen = script(
        [("run_cases", {}), ("save_cases", {}), *steps(batch().model_dump(mode="json"))]
    )
    await generate_drafts(ctx, "检查", model=model)
    assert len([p for p in seen if p.outcome == "retried"]) == 2
    looping, _ = script([("list_cases", {})] * 16)
    with pytest.raises(UsageLimitExceeded):
        await generate_drafts(ctx, "循环", model=looping)


async def test_draft_cli_json(invoke, monkeypatch, tmp_path):
    await add_shop(invoke)
    model, _ = script(steps(batch(draft()).model_dump(mode="json")))
    monkeypatch.setattr("qp.cli.build_model", lambda name: model)
    path = tmp_path / "drafts.json"
    await invoke("draft", "补测", "--module", "order", "--json", path)
    data = json.loads(path.read_text())
    assert data["drafts"]["drafts"][0]["key"] == "d1" and data["messages"]


async def test_offline_override_without_key(invoke, session_factory, monkeypatch):
    from qp.agent.generate import generator_agent

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    await add_shop(invoke)
    model, _ = script(steps(batch().model_dump(mode="json")))
    with generator_agent.override(model=model):
        result = await generate_drafts(
            GenerationContext(session_factory=session_factory, module="order"), "补测"
        )
    assert result.drafts == batch()


async def test_long_literal_retry_uses_placeholders(invoke, session_factory):
    await add_shop(invoke)
    ctx = GenerationContext(session_factory=session_factory, module="order")
    case = {"title": "test", "method": "POST", "path": "/orders"}
    bad = batch(draft(case=case | {"body": {"nested": ["x" * 100]}}))
    good = batch(
        draft(
            case=case
            | {
                "body": {"remark": "{{text:200}}", "email": "{{email:254}}"},
                "assertions": [
                    {"type": "json_eq", "path": "data.remark", "expected": "{{text:200}}"}
                ],
            },
            basis="说明" * 100,
            coverage="覆盖" * 60,
        )
    )
    model, seen = script(steps(bad.model_dump(mode="json"), good.model_dump(mode="json")))
    result = await generate_drafts(ctx, "长度边界", model=model)
    assert result.drafts == good
    retried = [str(p.content) for p in seen if p.outcome == "retried"]
    assert len(retried) == 1 and "{{text:N}}" in retried[0] and "body.nested[0]" in retried[0]
