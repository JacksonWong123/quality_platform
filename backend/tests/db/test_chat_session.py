import pytest
from pydantic_ai import ToolApproved, ToolDenied
from sqlalchemy import select

from qp.agent.chat import ChatSession
from qp.agent.deps import AssistantDeps
from qp.agent.generate import generator_agent
from qp.db.models import Case
from tests.agent_helpers import script
from tests.db.test_cli import add_shop
from tests.db.test_generate import steps
from tests.unit.test_drafts import batch, draft


@pytest.mark.parametrize("decision,expected", [("all", ["a", "b"]), ("some", ["b"]), ("deny", [])])
async def test_chat_approval(decision, expected, invoke, session_factory):
    await add_shop(invoke)
    generator, _ = script(steps(batch(draft("a"), draft("b")).model_dump(mode="json")))
    model, seen = script(
        [("draft_cases", {"instruction": "补测"}), ("save_cases", {"batch_id": "b1"}), "完成"]
    )
    chat = ChatSession(AssistantDeps(session_factory=session_factory, module="order"), model=model)
    events = []
    with generator_agent.override(model=generator):
        turn = await chat.send("补测", events.append)
    (approval,) = turn.approvals
    assert approval.batch.drafts.drafts[0].key == "a"
    async with session_factory() as s:
        assert not list(await s.scalars(select(Case)))
    choice = {
        "all": True,
        "some": ToolApproved(override_args={"batch_id": "b1", "keys": ["b"]}),
        "deny": ToolDenied("只补边界"),
    }[decision]
    done = await chat.resolve({approval.tool_call_id: choice}, events.append)
    assert done.text == "完成" and not done.approvals
    async with session_factory() as s:
        assert list(await s.scalars(select(Case.title).order_by(Case.position))) == expected
    assert any(
        e.event_kind == "function_tool_call" and e.part.tool_name == "draft_cases" for e in events
    )
    if decision == "deny":
        assert any("只补边界" in str(p.content) for p in seen)
    assert chat.messages and chat.deps.batches
    chat.clear()
    assert not chat.messages and not chat.deps.batches


async def test_concurrent_approval_only_resumes_once(invoke, session_factory):
    import asyncio

    await add_shop(invoke)
    generator, _ = script(steps(batch(draft("a")).model_dump(mode="json")))
    model, _ = script(
        [("draft_cases", {"instruction": "补测"}), ("save_cases", {"batch_id": "b1"}), "保存成功"]
    )
    chat = ChatSession(AssistantDeps(session_factory=session_factory, module="order"), model=model)
    with generator_agent.override(model=generator):
        (approval,) = (await chat.send("补测")).approvals
    choices = {approval.tool_call_id: True}
    turns = await asyncio.gather(
        chat.resolve(choices), chat.resolve(choices), return_exceptions=True
    )
    assert sum(isinstance(t, ValueError) for t in turns) == 1
    assert [t.text for t in turns if not isinstance(t, Exception)] == ["保存成功"]
