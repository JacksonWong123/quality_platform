from qp.agent.compare import ReportDiff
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
