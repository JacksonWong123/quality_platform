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
