import json

from pydantic_ai import ToolApproved, ToolDenied
from pydantic_ai.messages import FunctionToolCallEvent, ModelMessagesTypeAdapter
from rich.markdown import Markdown
from rich.table import Table

from qp.agent.compare import ReportDiff
from qp.engine.render import stringify
from qp.output.console import console, totals


def show_diff(diff: ReportDiff):
    for r in (diff.a, diff.b):
        console.print(f"Run {r.id}  {r.started_at} UTC  {r.base_url}  {totals(r)}")
    console.print(f"通过率变化 {diff.pass_rate_delta * 100:+.2f} 个百分点")
    for r in diff.changed:
        console.print(f"{r.title}  {r.before} → {r.after}")
        for rule in r.failed_assertions:
            console.print(
                f"  {rule.type} {rule.path or ''} 预期 {rule.expected}，实际 {rule.actual}"
            )
        if r.error:
            console.print(r.error)
    for root in diff.skip_roots:
        source = (
            f"{root.provider.title} ({root.provider_status})"
            if root.provider
            else "没有上游用例提供"
        )
        console.print(f"{root.title} 缺少 {root.variable}：{source}")
    for label, rows in [
        ("新增", diff.added),
        ("移除", diff.removed),
        ("用例已修改", diff.modified),
        ("持续未通过", diff.still_failing),
    ]:
        for row in rows:
            console.print(f"{label}  {row.title}")


def show_drafts(drafts, warnings, keys=None):
    console.print(drafts.summary)
    for point in drafts.covered:
        console.print(f"已覆盖  {point.point}  {point.case_id}")
    for draft in drafts.drafts:
        if keys is not None and draft.key not in keys:
            continue
        case = draft.case
        table = Table("字段", "草稿内容", title=f"{draft.key} · {draft.action} · {case.title}")
        table.add_row("请求", f"{case.method} {case.path}")
        for field in ("path_params", "query", "headers", "body", "extract", "assertions"):
            value = case.model_dump(mode="json")[field]
            if value or (field == "body" and case.body_type == "json"):
                table.add_row(field, stringify(value))
        table.add_row("覆盖点", draft.coverage)
        table.add_row("依据", draft.basis)
        table.add_row(
            "更新目标" if draft.target_case_id else "插入位置",
            str(draft.target_case_id or draft.insert_after or "模块末尾"),
        )
        if draft.is_prerequisite:
            table.add_row("前置用例", "是")
        if draft.needs_confirmation:
            table.add_row("⚠ 需确认", draft.confirmation_note)
        console.print(table)
    for warning in warnings:
        console.print(warning, style="yellow")


def show_event(event):
    if isinstance(event, FunctionToolCallEvent):
        console.print(f"◆ {event.part.tool_name}({event.part.args_as_json_str()})", style="cyan")


async def ask_approval(approval, prompt):
    show_drafts(approval.batch.drafts, approval.batch.warnings, approval.keys)
    while True:
        action = (await prompt("a 全部保存 / s 选择 key / r 拒绝并反馈 > ")).strip().lower()
        if action == "a":
            return True
        if action == "r":
            return ToolDenied(message=await prompt("修改意见 > "))
        if action == "s":
            keys = (await prompt("要保存的 key（空格或逗号分隔）> ")).replace(",", " ").split()
            if keys and set(keys) <= set(approval.keys):
                return ToolApproved(override_args={"batch_id": approval.batch_id, "keys": keys})
            console.print(f"可选 key：{', '.join(approval.keys)}")
        elif action == "/exit":
            raise EOFError
        else:
            console.print("请输入 a、s 或 r。")


def transcript_segment(chat):
    return {
        "messages": ModelMessagesTypeAdapter.dump_python(chat.messages, mode="json"),
        "batches": {k: b.model_dump(mode="json") for k, b in chat.deps.batches.items()},
    }


async def chat_loop(chat, prompt, transcript=None):
    cleared = []
    try:
        while True:
            text = (await prompt("qp > ")).strip()
            if text == "/exit":
                break
            if text == "/clear":
                if transcript and chat.messages:
                    cleared.append(transcript_segment(chat))
                chat.clear()
                console.print("已清空会话")
                continue
            if not text:
                continue
            turn = await chat.send(text, show_event)
            while True:
                if turn.text:
                    console.print(Markdown(turn.text))
                if not turn.approvals:
                    break
                decisions = {p.tool_call_id: await ask_approval(p, prompt) for p in turn.approvals}
                turn = await chat.resolve(decisions, show_event)
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        if transcript:
            data = transcript_segment(chat)
            if cleared:
                data["cleared_sessions"] = cleared
            transcript.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
