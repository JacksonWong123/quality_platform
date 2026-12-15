from uuid import UUID

from pydantic_ai import ModelRetry, RunContext
from sqlalchemy import func, select

from qp.agent.deps import AssistantDeps, scoped_module
from qp.agent.drafts import requires
from qp.db.models import Case, Endpoint, Module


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
