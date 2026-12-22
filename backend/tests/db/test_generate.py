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


async def test_long_string_retry_and_run_isolation(invoke, session_factory):
    await add_shop(invoke)
    ctx = GenerationContext(session_factory=session_factory, module="order")
    value = "".join(str(i).rjust(10, "-") for i in range(10, 101, 10))
    case = {"title": "test", "method": "GET", "path": "/orders"}
    good = batch(draft(case=case | {"body": {"nested": [value + "@example.org"]}}))
    bad = batch(draft(case=case | {"body": {"nested": ["x" * 100]}}))
    model, seen = script(
        steps(
            bad.model_dump(mode="json"),
            ("make_string", {"length": 100}),
            good.model_dump(mode="json"),
        )
    )
    result = await generate_drafts(ctx, "长度边界", model=model)
    assert result.drafts == good
    assert any(p.outcome == "retried" and "make_string" in str(p.content) for p in seen)
    assert any(p.content == value for p in seen)

    exempt = batch(draft(case=case | {"body": ["x" * 99, "x" * 100 + "{{run_id}}"]}))
    model, seen = script(steps(good.model_dump(mode="json"), exempt.model_dump(mode="json")))
    result = await generate_drafts(ctx, "另一批", model=model)
    assert result.drafts == exempt
    assert any(p.outcome == "retried" and "make_string" in str(p.content) for p in seen)


async def test_make_string_bounds_and_assertions(invoke, session_factory):
    await add_shop(invoke)
    ctx = GenerationContext(session_factory=session_factory, module="order")
    case = {
        "title": "test",
        "method": "GET",
        "path": "/orders",
        "assertions": [{"type": "json_eq", "path": "data.x", "expected": "x" * 100}],
    }
    model, seen = script(
        steps(
            ("make_string", {"length": 0}),
            ("make_string", {"length": 10001}),
            ("make_string", {"length": 100}),
            batch(draft(case=case)).model_dump(mode="json"),
            batch().model_dump(mode="json"),
        )
    )
    result = await generate_drafts(ctx, "测试", model=model)
    assert result.drafts == batch()
    assert len([p for p in seen if p.outcome == "retried"]) == 3
