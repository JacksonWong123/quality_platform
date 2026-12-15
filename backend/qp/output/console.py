import os
from pathlib import Path

from rich.console import Console
from rich.table import Table
from rich.text import Text

from qp.engine.render import stringify
from qp.engine.runner import RunResult, RunSummary

console = Console(highlight=False, markup=False)


def problem(result):
    if result.missing_vars:
        text = "缺少变量: " + ", ".join(result.missing_vars)
        return f"{text}。{result.error}" if result.error else text
    return result.error or next((a.message for a in result.assertion_results if not a.passed), "")


def show_result(result: RunResult):
    color = {"pass": "green", "fail": "red", "skip": "yellow", "error": "bold red"}[result.status]
    console.print(
        Text(
            f"{result.status.upper()}  [{result.position}] {result.case_snapshot['title']} "
            f"({result.duration_ms} ms)",
            style=color,
        )
    )
    if result.status == "fail" and result.assertion_results:
        table = Table("结果", "类型", "路径", "预期", "实际")
        for a in result.assertion_results:
            table.add_row(
                "✓" if a.passed else "✗",
                a.type,
                a.path or "",
                Text(stringify(a.expected)),
                Text("<missing>" if a.missing else stringify(a.actual)),
            )
        console.print(table)
    if result.error or result.missing_vars:
        console.print(problem(result))


def totals(summary):
    return (
        f"通过率 {summary.pass_rate:.0%}（{summary.passed}/{summary.total}）｜"
        f"共 {summary.total} 条，"
        f"失败 {summary.failed} 条，跳过 {summary.skipped} 条，出错 {summary.errored} 条"
    )


def show_summary(summary: RunSummary):
    console.print(f"Run {summary.id}  {summary.module}  {summary.status}  {summary.base_url}")
    console.print(totals(summary))
    if summary.error:
        console.print(summary.error)


def github_summary(summary):
    filename = os.getenv("GITHUB_STEP_SUMMARY")
    if filename:
        lines = [f"### {summary.module} · Run {summary.id}", "", totals(summary), ""]
        for r in summary.results:
            if r.status != "pass":
                lines.append(
                    f"- {r.status.upper()} [{r.position}] {r.case_snapshot['title']} — {problem(r)}"
                )
        with Path(filename).open("a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n\n")
