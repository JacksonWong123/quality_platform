from contextlib import AsyncExitStack
from dataclasses import dataclass
from datetime import datetime
from inspect import isawaitable
from secrets import token_hex
from time import perf_counter

import httpx
from sqlalchemy import select, update

from qp.config import Settings
from qp.db.base import utc_now
from qp.db.models import Case, Module, Result, Run, Service
from qp.engine.assertions import NON_JSON, evaluate
from qp.engine.http import build_request, send
from qp.engine.jsonpath import MISSING, resolve
from qp.engine.models import CaseOutcome, CaseSpec, Model, Scope


@dataclass(frozen=True)
class Context:
    base_url: str
    common_headers: dict
    scope: Scope
    client: httpx.AsyncClient


async def execute_case(case: CaseSpec, variables: dict, ctx: Context) -> CaseOutcome:
    started = perf_counter()
    outcome = CaseOutcome(status="error")
    try:
        request, rules, missing = build_request(case, ctx.base_url, ctx.common_headers, variables)
        outcome.request = request
        if missing:
            outcome.missing_vars = sorted(missing)
            if ctx.scope == "single":
                outcome.error = "单条运行只有 run_id，可用 --from 从上游用例开始"
            else:
                outcome.status = "skip"
            return outcome
        response, body = await send(ctx.client, request)
    except (ValueError, httpx.HTTPError, httpx.InvalidURL) as exc:
        outcome.error = f"{type(exc).__name__}: {exc}"
        return outcome
    finally:
        outcome.duration_ms = round((perf_counter() - started) * 1000)
    outcome.response = response
    outcome.assertion_results = [evaluate(rule, response["status"], body) for rule in rules]
    outcome.status = "fail"
    if all(result.passed for result in outcome.assertion_results):
        extracted = {}
        for rule in case.extract:
            value = MISSING if body is NON_JSON else resolve(body, rule.path)
            if value is not MISSING:
                extracted[rule.var] = value
            elif rule.required:
                outcome.error = f"提取失败，缺少必需路径 {rule.path!r}"
                return outcome
        variables.update(extracted)
        outcome.extracted = extracted
        outcome.status = "pass"
    return outcome


class RunResult(CaseOutcome):
    run_id: int
    position: int
    case_id: str
    case_snapshot: dict


class RunSummary(Model):
    id: int
    module: str
    module_id: int | None = None
    scope: Scope
    status: str
    base_url: str
    started_at: datetime
    total: int
    passed: int
    failed: int
    skipped: int
    errored: int
    error: str | None = None
    results: list[RunResult]

    @property
    def pass_rate(self):
        return self.passed / self.total if self.total else 0.0

    @property
    def exit_code(self):
        if self.errored or self.status == "error":
            return 2
        return int(bool(self.failed or self.skipped))

    @classmethod
    def from_run(cls, row, module, results):
        return cls(
            **{k: getattr(row, k) for k in cls.model_fields if k not in {"module", "results"}},
            module=module,
            results=results,
        )


async def _start(factory, module_id, scope, case_id, base_url):
    if scope not in {"module", "from", "single"} or (case_id is None) != (scope == "module"):
        raise ValueError("Invalid run scope or starting case")
    async with factory.begin() as session:
        query = select(Case)
        if case_id is not None:
            start = await session.get(Case, str(case_id))
            if start is None or module_id not in {None, start.module_id}:
                raise ValueError("起始用例不存在或不属于指定模块")
            module_id = start.module_id
            query = query.where(
                Case.id == start.id if scope == "single" else Case.position >= start.position
            )
        pair = (
            await session.execute(
                select(Module, Service).join(Service).where(Module.id == module_id)
            )
        ).one_or_none()
        if pair is None:
            raise ValueError("模块不存在")
        module, service = pair
        cases = await session.scalars(
            query.where(Case.module_id == module_id).order_by(Case.position, Case.id)
        )
        snapshots = [(c.position, c.spec()) for c in cases]
        row = Run(
            module_id=module_id,
            scope=scope,
            start_case_id=str(case_id) if case_id else None,
            total=len(snapshots),
            is_report=scope == "module",
            base_url=base_url or service.base_url,
            run_vars_seed={"run_id": token_hex(6)},
        )
        session.add(row)
        await session.flush()
        return (
            RunSummary.from_run(row, module.name, []),
            snapshots,
            dict(row.run_vars_seed),
            service.common_headers,
        )


async def run(
    session_factory,
    *,
    module_id=None,
    scope: Scope,
    case_id=None,
    on_progress=None,
    base_url=None,
    client=None,
) -> RunSummary:
    summary, cases, variables, headers = await _start(
        session_factory, module_id, scope, case_id, base_url
    )
    query = update(Run).where(Run.id == summary.id)
    try:
        async with AsyncExitStack() as stack:
            if client is None:
                client = await stack.enter_async_context(
                    httpx.AsyncClient(timeout=Settings().http_timeout)
                )
            ctx = Context(summary.base_url, headers, scope, client)
            for position, case in cases:
                outcome = await execute_case(case, variables, ctx)
                result = RunResult(
                    **outcome.model_dump(),
                    case_id=str(case.id),
                    position=position,
                    run_id=summary.id,
                    case_snapshot=case.model_dump(mode="json"),
                )
                counter = {
                    "pass": "passed",
                    "fail": "failed",
                    "skip": "skipped",
                    "error": "errored",
                }[result.status]
                count = getattr(summary, counter) + 1
                async with session_factory.begin() as session:
                    session.add(Result(**result.model_dump()))
                    await session.execute(query.values({counter: count}))
                setattr(summary, counter, count)
                summary.results.append(result)
                if on_progress is not None:
                    pending = on_progress(result)
                    if isawaitable(pending):
                        await pending
        async with session_factory.begin() as session:
            await session.execute(query.values(status="finished", finished_at=utc_now()))
        summary.status = "finished"
        return summary
    except Exception as exc:
        async with session_factory.begin() as session:
            await session.execute(
                query.values(status="error", error=str(exc), finished_at=utc_now())
            )
        raise
