import asyncio
from dataclasses import dataclass, field
from inspect import isawaitable

from pydantic_ai import (
    Agent,
    DeferredToolRequests,
    DeferredToolResults,
    ModelRetry,
    RunContext,
    Tool,
    ToolApproved,
    ToolDenied,
)
from pydantic_ai.messages import (
    FunctionToolCallEvent,
    FunctionToolResultEvent,
    ModelMessage,
    TextPart,
)

from qp.agent.deps import AssistantDeps, DraftBatch, scoped_module
from qp.agent.drafts import apply_drafts
from qp.agent.generate import context_description, generate_drafts
from qp.agent.model import run_model
from qp.agent.prompts import CHAT
from qp.agent.tools import READ_TOOLS, RUN_TOOLS


async def draft_cases(
    ctx: RunContext[AssistantDeps],
    instruction: str,
    revise_batch: str | None = None,
    feedback: str | None = None,
) -> dict:
    """起草当前模块的用例，或根据反馈修订之前的一批草稿。"""
    previous = None
    if revise_batch is not None:
        if revise_batch not in ctx.deps.batches:
            raise ModelRetry(f"未知批次 {revise_batch}")
        previous = ctx.deps.batches[revise_batch].drafts
    result = await generate_drafts(
        ctx.deps,
        instruction,
        model=ctx.model,
        previous=previous,
        feedback=feedback,
        usage=ctx.usage,
    )
    batch_id = f"b{len(ctx.deps.batches) + 1}"
    ctx.deps.batches[batch_id] = DraftBatch(**result.model_dump())
    return {
        "batch_id": batch_id,
        "summary": result.drafts.summary,
        "warnings": result.warnings,
        "covered": [p.model_dump(mode="json") for p in result.drafts.covered],
        "drafts": [
            {"key": d.key, "title": d.case.title, "coverage": d.coverage}
            for d in result.drafts.drafts
        ],
    }


def check_batch(ctx: RunContext[AssistantDeps], batch_id: str, keys: list[str] | None = None):
    batch = ctx.deps.batches.get(batch_id)
    if batch is None:
        raise ModelRetry(f"未知批次 {batch_id}")
    available = {d.key for d in batch.drafts.drafts}
    if keys is not None and (unknown := set(keys) - available):
        raise ModelRetry(f"未知草稿 key: {sorted(unknown)}")


async def save_cases(
    ctx: RunContext[AssistantDeps], batch_id: str, keys: list[str] | None = None
) -> dict:
    """请求人工批准保存指定批次；省略 keys 将保存整批。"""
    batch = ctx.deps.batches[batch_id]
    selected = {d.key for d in batch.drafts.drafts} if keys is None else set(keys)
    # A later approval may select a draft anchored to an already saved draft.
    pending = []
    for draft in batch.drafts.drafts:
        if draft.key not in batch.saved:
            if draft.insert_after in batch.saved:
                draft = draft.model_copy(
                    update={"insert_after": str(batch.saved[draft.insert_after])}
                )
            pending.append(draft)
    try:
        async with ctx.deps.session_factory.begin() as s:
            module = await scoped_module(s, ctx.deps)
            result = await apply_drafts(
                s,
                module.id,
                batch.drafts.model_copy(update={"drafts": pending}),
                selected - batch.saved.keys(),
            )
    except ValueError as exc:
        raise ModelRetry(str(exc)) from exc
    batch.saved.update(result.created)
    batch.saved.update(
        {d.key: d.target_case_id for d in pending if d.key in selected and d.action == "update"}
    )
    return result.model_dump(mode="json")


chat_agent = Agent(
    None,
    output_type=[str, DeferredToolRequests],
    deps_type=AssistantDeps,
    instructions=CHAT,
    tools=[
        *READ_TOOLS,
        *RUN_TOOLS,
        draft_cases,
        Tool(save_cases, requires_approval=True, args_validator=check_batch),
    ],
    max_tool_concurrency=1,
)


@dataclass
class Approval:
    tool_call_id: str
    batch_id: str
    keys: list[str]
    batch: DraftBatch


@dataclass
class Turn:
    text: str
    approvals: list[Approval] = field(default_factory=list)


class ChatSession:
    def __init__(self, deps: AssistantDeps, *, model=None):
        self.deps = deps
        self.model = model
        self._turn_lock = asyncio.Lock()
        self.messages: list[ModelMessage] = []
        self.pending: list[Approval] = []

    def clear(self):
        if self._turn_lock.locked():
            raise ValueError("请等待当前对话轮次完成")
        self.messages.clear()
        self.pending.clear()
        self.deps.batches.clear()

    async def send(self, text, on_event=None) -> Turn:
        async with self._turn_lock:
            if self.pending:
                raise ValueError("请先处理待审批草稿")
            return await self._run(text, None, on_event)

    async def resolve(self, decisions, on_event=None) -> Turn:
        async with self._turn_lock:
            if not self.pending or decisions.keys() != {p.tool_call_id for p in self.pending}:
                raise ValueError("审批结果必须对应当前所有待审批项")
            for p in self.pending:
                decision = decisions[p.tool_call_id]
                if not isinstance(decision, (bool, ToolApproved, ToolDenied)):
                    raise ValueError("无效的审批决定")
                if isinstance(decision, ToolApproved) and decision.override_args is not None:
                    args = decision.override_args
                    if (
                        args.get("batch_id") != p.batch_id
                        or not isinstance(args.get("keys"), list)
                        or not set(args["keys"]) <= set(p.keys)
                    ):
                        raise ValueError("审批只能选择当前请求中的草稿")
            return await self._run(None, DeferredToolResults(approvals=decisions), on_event)

    async def _run(self, text, deferred, on_event):
        async def events(ctx, stream):
            async for event in stream:
                if isinstance(event, (FunctionToolCallEvent, FunctionToolResultEvent)):
                    result = on_event(event)
                    if isawaitable(result):
                        await result

        result = await chat_agent.run(
            text,
            deps=self.deps,
            model=run_model(chat_agent, self.model),
            message_history=self.messages,
            instructions=await context_description(self.deps),
            deferred_tool_results=deferred,
            event_stream_handler=events if on_event else None,
        )
        self.messages = result.all_messages()
        self.pending = []
        if isinstance(result.output, str):
            return Turn(result.output)
        for call in result.output.approvals:
            args = result.output.validated_args.get(call.tool_call_id, call.args_as_dict())
            batch = self.deps.batches[args["batch_id"]]
            keys = args.get("keys")
            self.pending.append(
                Approval(
                    call.tool_call_id,
                    args["batch_id"],
                    [d.key for d in batch.drafts.drafts] if keys is None else keys,
                    batch,
                )
            )
        summary = "\n".join(
            p.content for m in result.new_messages() for p in m.parts if isinstance(p, TextPart)
        )
        return Turn(summary, self.pending.copy())
