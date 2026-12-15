from sqlalchemy import select

from qp.db.models import Module, Result, Run
from qp.engine.runner import RunResult, RunSummary


async def load_run(factory, run_id: int, module_id: int | None = None) -> RunSummary:
    async with factory() as session:
        query = select(Run, Module.name).join(Module).where(Run.id == run_id)
        if module_id is not None:
            query = query.where(Run.module_id == module_id)
        pair = (await session.execute(query)).one_or_none()
        if pair is None:
            raise ValueError(f"运行记录不存在: {run_id}")
        row, name = pair
        results = await session.scalars(
            select(Result).where(Result.run_id == run_id).order_by(Result.position)
        )
        return RunSummary.from_run(
            row, name, [RunResult.model_validate(r, from_attributes=True) for r in results]
        )


async def recent_reports(factory, module_id: int, n: int) -> list[RunSummary]:
    async with factory() as session:
        rows = await session.execute(
            select(Run, Module.name)
            .join(Module)
            .where(Run.module_id == module_id, Run.is_report.is_(True))
            .order_by(Run.id.desc())
            .limit(n)
        )
        return [RunSummary.from_run(row, name, []) for row, name in rows]
