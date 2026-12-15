from uuid import UUID

from pydantic_ai import ModelRetry, RunContext
from sqlalchemy import func, select

from qp.agent.compare import ReportInfo, module_diff
from qp.agent.deps import AssistantDeps, scoped_module
from qp.agent.drafts import requires
from qp.db.models import Case, Endpoint, Module, Run
from qp.engine.models import Scope
from qp.engine.render import stringify
from qp.engine.runner import run
from qp.output.console import totals
from qp.reports import load_run, recent_reports


async def module_for(session, deps, module=None):
    try:
        return await scoped_module(session, deps, module)
    except ValueError as exc:
        raise ModelRetry(str(exc)) from exc


async def list_modules(ctx: RunContext[AssistantDeps]) -> list[dict]:
    """列出当前服务内的模块及用例数。"""
    async with ctx.deps.session_factory() as session:
        module = await module_for(session, ctx.deps)
        rows = await session.execute(
            select(Module.name, func.count(Case.id))
            .outerjoin(Case)
            .where(Module.service_id == module.service_id)
            .group_by(Module.id, Module.name)
            .order_by(Module.name)
        )
        return [{"name": name, "count": count} for name, count in rows]


def case_details(row):
    case = row.spec()
    return {
        **case.model_dump(mode="json", exclude={"notes"}),
        "position": row.position,
        "provides": [r.var for r in case.extract],
        "requires": sorted(requires(case)),
    }


async def list_cases(
    ctx: RunContext[AssistantDeps], module: str | None = None, title_contains: str | None = None
) -> list[dict]:
    """按执行顺序读取用例。可按模块或标题子串筛选候选。"""
    async with ctx.deps.session_factory() as session:
        row = await module_for(session, ctx.deps, module)
        query = select(Case).where(Case.module_id == row.id)
        if title_contains:
            query = query.where(Case.title.contains(title_contains, autoescape=True))
        return [
            case_details(c) for c in await session.scalars(query.order_by(Case.position, Case.id))
        ]


async def get_case(ctx: RunContext[AssistantDeps], case_id: UUID) -> dict:
    """按 UUID 读取当前模块的一条用例。"""
    async with ctx.deps.session_factory() as session:
        module = await module_for(session, ctx.deps)
        row = await session.get(Case, str(case_id))
        if row is None or row.module_id != module.id:
            raise ModelRetry("用例不存在或不属于当前模块")
        return case_details(row)


def active_endpoints(module):
    return select(Endpoint).where(
        Endpoint.service_id == module.service_id, Endpoint.is_deleted.is_(False)
    )


async def list_endpoints(ctx: RunContext[AssistantDeps]) -> list[dict]:
    """列出当前服务有效接口的 method、path、tag 和摘要。"""
    async with ctx.deps.session_factory() as session:
        module = await module_for(session, ctx.deps)
        rows = await session.scalars(
            active_endpoints(module).order_by(Endpoint.path, Endpoint.method)
        )
        return [{k: getattr(r, k) for k in ("method", "path", "tag", "summary")} for r in rows]


async def get_endpoint_spec(ctx: RunContext[AssistantDeps], method: str, path: str) -> dict:
    """读取指定 method/path 的 OpenAPI operation，含已展开的请求与响应 schema。"""
    async with ctx.deps.session_factory() as session:
        module = await module_for(session, ctx.deps)
        row = await session.scalar(
            active_endpoints(module).where(Endpoint.method == method.upper(), Endpoint.path == path)
        )
        if row is None:
            raise ModelRetry(f"接口不存在: {method} {path}")
        return row.spec


READ_TOOLS = [list_modules, list_cases, get_case, list_endpoints, get_endpoint_spec]


async def run_cases(
    ctx: RunContext[AssistantDeps],
    scope: Scope,
    module: str | None = None,
    case_id: UUID | None = None,
) -> dict:
    """运行完整模块、单条用例（single）或从指定用例开始（from），返回汇总和失败原因。"""
    deps = ctx.deps
    async with deps.session_factory() as session:
        target = await module_for(session, deps, module)
    try:
        summary = await run(
            deps.session_factory,
            module_id=target.id,
            scope=scope,
            case_id=case_id,
            base_url=deps.base_url,
            client=deps.http_client,
        )
    except ValueError as exc:
        raise ModelRetry(str(exc)) from exc
    failed = []
    for r in summary.results:
        if r.status != "pass":
            failed.append(
                {
                    "case_id": r.case_id,
                    "title": r.case_snapshot["title"],
                    "status": r.status,
                    "first_failed_assertion": next(
                        (a.model_dump() for a in r.assertion_results if not a.passed), None
                    ),
                    "missing_vars": r.missing_vars,
                    "error": r.error,
                }
            )
    return {"run_id": summary.id, "summary": totals(summary), "failed_cases": failed}


def result_details(row):
    detail = row.model_dump(exclude={"case_snapshot"})
    detail["title"] = row.case_snapshot["title"]
    if response := detail["response"]:
        data = stringify(response["body"]).encode()
        if len(data) > 2048:
            response.update(body=data[:2048].decode(errors="ignore"), body_truncated=True)
    return detail


async def get_run_result(
    ctx: RunContext[AssistantDeps], run_id: int, case_id: UUID | None = None
) -> dict:
    """读取运行中的请求、响应与断言结果，可按用例 UUID 筛选。"""
    async with ctx.deps.session_factory() as session:
        module = await module_for(session, ctx.deps)
        owner = await session.scalar(
            select(Run.module_id)
            .join(Module)
            .where(Run.id == run_id, Module.service_id == module.service_id)
        )
        if owner is None:
            raise ModelRetry("当前服务中没有该运行记录")
    report = await load_run(ctx.deps.session_factory, run_id, owner)
    if case_id is not None:
        for row in report.results:
            if row.case_id == str(case_id):
                return result_details(row)
        raise ModelRetry("用例不属于该次运行")
    return {
        "run_id": report.id,
        "summary": totals(report),
        "results": [result_details(r) for r in report.results],
    }


async def list_reports(
    ctx: RunContext[AssistantDeps], module: str | None = None, limit: int = 5
) -> list[dict]:
    """按时间倒序列出模块报告。"""
    if limit < 1:
        raise ModelRetry("limit 必须为正整数")
    async with ctx.deps.session_factory() as session:
        target = await module_for(session, ctx.deps, module)
    reports = await recent_reports(ctx.deps.session_factory, target.id, limit)
    return [
        ReportInfo.model_validate(r, from_attributes=True).model_dump(mode="json") for r in reports
    ]


async def compare_reports(
    ctx: RunContext[AssistantDeps],
    module: str | None = None,
    a: int | None = None,
    b: int | None = None,
) -> dict:
    """比较同一模块两份报告。不提供两个 run ID 时比较最近两次整模块运行。"""
    async with ctx.deps.session_factory() as session:
        target = await module_for(session, ctx.deps, module)
    try:
        diff = await module_diff(ctx.deps.session_factory, target.id, a, b)
    except ValueError as exc:
        raise ModelRetry(str(exc)) from exc
    return diff.model_dump(mode="json")


RUN_TOOLS = [run_cases, get_run_result, list_reports, compare_reports]
