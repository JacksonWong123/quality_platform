import asyncio
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

import httpx
import typer
from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.agent.model import build_model
from qp.config import Settings
from qp.db.session import make_engine
from qp.eval.catalog import load_catalog
from qp.eval.compare import compare
from qp.eval.generators import ModelGenerator, ReferenceGenerator
from qp.eval.pipeline import evaluate
from qp.eval.report import audit, render_report, review
from qp.eval.results import provenance, source_dirty
from qp.eval.sut import ComposeSut, ExternalSut
from qp.eval.tasks import ROOT, TASKS, check_tasks, load_tasks
from qp.eval.workspace import evaluation_lock, prepare_database

app = typer.Typer(no_args_is_help=True)
Positive = Annotated[int, typer.Option(min=1)]


def invoke(func, *args, **kwargs):
    try:
        return func(*args, **kwargs)
    except Exception as exc:
        typer.echo(f"错误: {exc}", err=True)
        raise typer.Exit(2) from exc


def pinned(origin, directory, tasks):
    """`origin`, made dirty when the task directory or a seed is not committed as it is:
    the worktree check covers the repository, not inputs --tasks brings from elsewhere."""
    inputs = {Path(directory), *(t.seed for t in tasks)}
    outside = any(source_dirty(path) for path in inputs)
    return origin | {"dirty": origin["dirty"] or outside}


def checked(directory):
    catalog = load_catalog()
    tasks = load_tasks(directory)
    check_tasks(tasks, catalog)
    return tasks, catalog


@app.command()
def check(tasks: Path = TASKS):
    definitions, catalog = invoke(checked, tasks)
    typer.echo(f"{len(definitions)} 个任务，{len(catalog)} 个开关条目，参考答案校验通过")


def selection(raw, available):
    names = list(dict.fromkeys(x.strip() for x in raw.split(",")))
    if unknown := set(names) - set(available):
        raise ValueError(f"未知选项 {sorted(unknown)}")
    return names


async def run_eval(tasks, only, repeat, model, bugs, concurrency, sut, base_url, out, fresh):
    # Taken before any input is read, so a change made while loading still counts.
    origin = await asyncio.to_thread(provenance)
    definitions, catalog = checked(tasks)
    origin = await asyncio.to_thread(pinned, origin, tasks, definitions)
    if only:
        selected = selection(only, [t.id for t in definitions])
        definitions = [t for t in definitions if t.id in selected]
    requested = (
        list(catalog) if bugs == "all" else [] if bugs == "none" else selection(bugs, catalog)
    )
    if sut == "external" and requested:
        raise ValueError("external SUT requires --bugs none")
    unavailable = [name for name in requested if not catalog[name].implemented]
    enabled = [name for name in requested if catalog[name].implemented]
    settings = Settings()
    model = model or settings.ai_model
    generator = ReferenceGenerator() if model == "reference" else ModelGenerator(build_model(model))
    out = out or ROOT / "evals/results" / datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    engine = make_engine(settings.eval_database_url)
    try:
        async with evaluation_lock(engine):
            if out.exists() and (not out.is_dir() or any(out.iterdir())):
                raise ValueError(f"result directory must be empty: {out}")
            await prepare_database(engine, fresh)
            async with httpx.AsyncClient(timeout=settings.http_timeout) as client:
                controller = (ComposeSut if sut == "compose" else ExternalSut)(base_url, client)
                code = await evaluate(
                    factory=async_sessionmaker(engine, expire_on_commit=False),
                    controller=controller,
                    client=client,
                    base_url=base_url,
                    generator=generator,
                    model=model,
                    tasks=definitions,
                    catalog=catalog,
                    bugs=enabled,
                    unavailable=unavailable,
                    repeat=repeat,
                    concurrency=concurrency,
                    out=out,
                    origin=origin,
                )
    finally:
        await engine.dispose()
    typer.echo(str(out / "report.md"))
    return code


@app.command()
def run(
    tasks: Path = TASKS,
    only: str | None = None,
    repeat: Positive = 3,
    model: str | None = None,
    bugs: str = "all",
    concurrency: Positive = 3,
    sut: Literal["compose", "external"] = "compose",
    base_url: str = "http://127.0.0.1:8001",
    out: Path | None = None,
    fresh: bool = False,
):
    code = invoke(
        asyncio.run,
        run_eval(tasks, only, repeat, model, bugs, concurrency, sut, base_url, out, fresh),
    )
    raise typer.Exit(code)


@app.command("report")
def report_command(directory: Path):
    invoke(render_report, directory)
    typer.echo(str(directory / "report.md"))


@app.command("review")
def review_command(directory: Path):
    invoke(review, directory)


@app.command("audit")
def audit_command(
    directory: Path,
    by: Annotated[str, typer.Option(help="抽查人，写进 labels.yaml")],
    kind: Annotated[
        str, typer.Option(help="human：人工抽查；agent：AI 助手抽查，可信度不计为人工")
    ],
    n: Positive = 20,
    seed: int = 0,
):
    invoke(audit, directory, n, seed, by, kind)


@app.command("compare")
def compare_command(
    a: Path,
    b: Path,
    allow_task_diff: Annotated[
        bool, typer.Option(help="任务定义不同时仍然比较，只输出警告")
    ] = False,
):
    typer.echo(invoke(compare, a, b, allow_task_diff=allow_task_diff))


@app.command("rescore")
def rescore_command(
    directory: Path,
    out: Annotated[Path, typer.Option()],
    tasks: Path = TASKS,
    stale_bugs: Annotated[
        bool, typer.Option(help="开关定义变了时仍然重评分，把这些开关标为已失效、不参与对比")
    ] = False,
):
    from qp.eval.rescore import rescore

    origin = provenance()
    definitions, _ = invoke(checked, tasks)
    origin = pinned(origin, tasks, definitions)
    invoke(asyncio.run, rescore(directory, out, definitions, stale_bugs=stale_bugs, origin=origin))
    typer.echo(str(out / "report.md"))


labels_app = typer.Typer(no_args_is_help=True)
app.add_typer(labels_app, name="labels")


@labels_app.command("export")
def labels_export(
    directory: Path,
    out: Annotated[Path, typer.Option()],
    merge: Annotated[Path | None, typer.Option(help="沿用这份 review.yaml 里的类别和备注")] = None,
    tasks: Path = TASKS,
):
    from qp.eval.labels import export_labels

    count = invoke(export_labels, directory, out, tasks=tasks, merge=merge)
    typer.echo(f"导出 {count} 条待确认归因")


@labels_app.command("import")
def labels_import(directory: Path, file: Path):
    from qp.eval.labels import import_labels

    typer.echo(f"导入 {invoke(import_labels, directory, file)} 条已确认归因")


@labels_app.command("migrate")
def labels_migrate(
    directory: Path,
    out: Annotated[Path, typer.Option()],
    source: Annotated[
        str | None, typer.Option("--from", help="旧标注所属的运行 id，默认取重评分的来源")
    ] = None,
    tasks: Path = TASKS,
):
    from qp.eval.labels import migrate_labels

    carried, unmatched = invoke(migrate_labels, directory, out, source, tasks=tasks)
    typer.echo(f"带入 {carried} 条旧标注，均待确认；写入 {out}")
    if unmatched:
        typer.echo(f"对应不上、未导入的旧条目 {len(unmatched)} 条：")
        for key in unmatched:
            typer.echo(f"  {key}")


regressions_app = typer.Typer(no_args_is_help=True)
app.add_typer(regressions_app, name="regressions")


@regressions_app.command("extract")
def regressions_extract(directory: Path, corpus: Path | None = None):
    from qp.eval.regressions import CORPUS, extract
    from qp.eval.report import LABELS

    count = invoke(extract, directory, LABELS, corpus or CORPUS)
    typer.echo(f"新增 {count} 条误判语料，请逐条填写 expect")
