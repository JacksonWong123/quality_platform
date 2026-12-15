import asyncio
import json
from pathlib import Path
from typing import Annotated
from uuid import UUID

import httpx
import typer
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.config import Settings
from qp.db.models import Endpoint, Module, Result, Run, Service
from qp.db.session import make_engine
from qp.engine.runner import RunResult, RunSummary, run
from qp.io.cases_yaml import export_module, find_module, import_file
from qp.io.openapi import sync_service
from qp.output.console import github_summary, show_result, show_summary, totals
from qp.output.junit import write_junit

app = typer.Typer(
    no_args_is_help=True, help="数据驱动的 API 自动化测试工具。", pretty_exceptions_enable=False
)
service_app = typer.Typer(no_args_is_help=True)
app.add_typer(service_app, name="service")


async def with_db(action, *args, **kwargs):
    engine = make_engine(Settings().database_url)
    try:
        return await action(async_sessionmaker(engine, expire_on_commit=False), *args, **kwargs)
    finally:
        await engine.dispose()


def dispatch(action, *args, **kwargs):
    try:
        return asyncio.run(with_db(action, *args, **kwargs))
    except Exception as exc:
        typer.echo(f"错误: {exc}", err=True)
        raise typer.Exit(2) from exc


Option = typer.Option


async def add_service(factory, name, base_url, openapi_url, openapi_file, header):
    if (openapi_url is None) == (openapi_file is None):
        raise ValueError("请指定 --openapi-url 或 --openapi-file")
    headers = {}
    for pair in header or []:
        key, sep, value = pair.partition("=")
        if not sep or not key.strip():
            raise ValueError("--header 需要 K=V")
        headers[key.strip()] = value
    if openapi_file:
        document = json.loads(openapi_file.read_text())
    else:
        async with httpx.AsyncClient(timeout=Settings().http_timeout) as client:
            response = await client.get(openapi_url)
            response.raise_for_status()
            document = response.json()
    await sync_service(
        factory,
        name=name,
        base_url=base_url,
        document=document,
        openapi_url=openapi_url,
        common_headers=headers,
    )
    typer.echo(f"已同步服务 {name}")


@service_app.command("add")
def service_add(
    name: Annotated[str, Option()],
    base_url: Annotated[str, Option()],
    openapi_url: str | None = None,
    openapi_file: Path | None = None,
    header: Annotated[list[str] | None, Option("--header")] = None,
):
    dispatch(add_service, name, base_url, openapi_url, openapi_file, header)


async def list_services(factory):
    async with factory() as s:
        for service in await s.scalars(select(Service).order_by(Service.name)):
            count = await s.scalar(
                select(func.count())
                .select_from(Endpoint)
                .where(Endpoint.service_id == service.id, Endpoint.is_deleted.is_(False))
            )
            modules = await s.scalars(
                select(Module.name).where(Module.service_id == service.id).order_by(Module.name)
            )
            typer.echo(f"{service.name}  {service.base_url}  {count} 个接口  {', '.join(modules)}")


@service_app.command("list")
def service_list():
    dispatch(list_services)


async def import_cases(factory, files, prune, dry_run, no_write_back):
    for path in files:
        result = await import_file(
            factory, path, prune=prune, dry_run=dry_run, write_back=not no_write_back
        )
        for warning in result.warnings:
            typer.echo(f"警告: {warning}", err=True)
        typer.echo(
            f"{result.module}：新增 {result.added}、更新 {result.updated}、"
            f"保留 {result.kept}、删除 {result.deleted}"
        )


@app.command("import")
def cases_import(
    files: list[Path],
    prune: bool = False,
    dry_run: bool = False,
    no_write_back: Annotated[bool, Option("--no-write-back")] = False,
):
    dispatch(import_cases, files, prune, dry_run, no_write_back)


async def write_export(factory, module, service, output):
    content = await export_module(factory, module, service)
    if output:
        output.write_text(content)
    else:
        typer.echo(content, nl=False)


@app.command("export")
def cases_export(
    module: Annotated[str, Option()],
    service: str | None = None,
    output: Annotated[Path | None, Option("-o", "--output")] = None,
):
    dispatch(write_export, module, service, output)


async def run_cases(factory, module, case, start, service, base_url, junit):
    if (case is None) == (module is None) or (start is not None and module is None):
        raise ValueError("使用 --case UUID、--module M 或 --module M --from UUID")
    if service and module is None:
        raise ValueError("--service 需要 --module")
    module_id = None
    if module:
        async with factory() as s:
            row, _ = await find_module(s, module, service)
            module_id = row.id
    scope = "single" if case else "from" if start else "module"
    summary = await run(
        factory,
        scope=scope,
        module_id=module_id,
        case_id=case or start,
        base_url=base_url,
        on_progress=show_result,
    )
    show_summary(summary)
    if junit:
        write_junit(summary, junit)
    github_summary(summary)
    return summary.exit_code


@app.command("run")
def run_command(
    module: str | None = None,
    case: UUID | None = None,
    start: Annotated[UUID | None, Option("--from")] = None,
    service: str | None = None,
    base_url: str | None = None,
    junit: Path | None = None,
):
    raise typer.Exit(dispatch(run_cases, module, case, start, service, base_url, junit))


report_app = typer.Typer(no_args_is_help=True)
app.add_typer(report_app, name="report")


async def list_reports(factory, module, service, limit):
    async with factory() as s:
        row, _ = await find_module(s, module, service)
        runs = await s.scalars(
            select(Run)
            .where(Run.module_id == row.id, Run.is_report.is_(True))
            .order_by(Run.id.desc())
            .limit(limit)
        )
        for record in runs:
            summary = RunSummary.from_run(record, row.name, [])
            typer.echo(
                f"Run {record.id}  {record.started_at} UTC  {record.status}  "
                f"{record.base_url}  {totals(summary)}"
            )


@report_app.command("list")
def report_list(
    module: Annotated[str, Option()],
    service: str | None = None,
    limit: Annotated[int, Option(min=1)] = 20,
):
    dispatch(list_reports, module, service, limit)


async def read_report(factory, run_id, module, service):
    if (run_id is None or service) and not module:
        raise ValueError("请指定 --module")
    async with factory() as s:
        query = select(Run, Module.name).join(Module)
        if module:
            row, _ = await find_module(s, module, service)
            query = query.where(Run.module_id == row.id)
        if run_id is None:
            query = query.where(Run.is_report.is_(True)).order_by(Run.id.desc()).limit(1)
        else:
            query = query.where(Run.id == run_id)
        pair = (await s.execute(query)).one_or_none()
        if pair is None:
            raise ValueError("运行记录不存在")
        record, name = pair
        rows = await s.scalars(
            select(Result).where(Result.run_id == record.id).order_by(Result.position)
        )
        results = [RunResult.model_validate(r, from_attributes=True) for r in rows]
        return RunSummary.from_run(record, name, results)


@report_app.command("show")
def report_show(
    run_id: Annotated[int | None, typer.Argument()] = None,
    module: str | None = None,
    service: str | None = None,
):
    summary = dispatch(read_report, run_id, module, service)
    for result in summary.results:
        show_result(result)
    show_summary(summary)
