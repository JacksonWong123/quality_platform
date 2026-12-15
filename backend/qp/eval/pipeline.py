import asyncio
import hashlib
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from time import perf_counter

from pydantic_ai.messages import ModelMessagesTypeAdapter

from qp.agent.drafts import apply_drafts
from qp.engine.runner import run
from qp.eval.attribution import issues_for, tool_sequence
from qp.eval.catalog import verify_catalog
from qp.eval.facts import execution_facts
from qp.eval.generators import GenerationFailure, ReferenceGenerator
from qp.eval.match import assess
from qp.eval.metrics import detected, draft_metrics, matrix
from qp.eval.results import write_json, write_lines
from qp.eval.sut import ComposeSut
from qp.eval.tasks import ROOT
from qp.eval.workspace import Workspace, create_workspace


@dataclass
class Sample:
    task: object
    repeat: int
    workspace: Workspace
    drafts: list = field(default_factory=list)
    ids: dict = field(default_factory=dict)
    tools: list = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    error: str | None = None
    error_stage: str | None = None
    generation_seconds: float = 0.0
    execution_seconds: float = 0.0
    run_ids: dict = field(default_factory=dict)
    clean_errors: dict = field(default_factory=dict)
    clean: dict = field(default_factory=dict)
    facts: dict = field(default_factory=dict)
    detections: dict = field(default_factory=dict)

    @property
    def id(self):
        if self.repeat < 0:
            return f"{self.task.id}-reference"
        return f"{self.task.id}-r{self.repeat}"


async def generate(sample, factory, generator, out):
    start = perf_counter()
    trace = {}
    stage = "generation_error"
    try:
        result = await generator.generate(factory, sample.task, sample.workspace)
        trace = result.model_dump(mode="json")
        sample.drafts = result.drafts.drafts
        sample.tools = tool_sequence(result.messages)
        sample.usage = trace["usage"]
        stage = "apply_error"
        async with factory.begin() as session:
            saved = await apply_drafts(session, sample.workspace.module_id, result.drafts)
        sample.ids = {d.key: str(d.target_case_id or saved.created[d.key]) for d in sample.drafts}
    except Exception as exc:
        sample.error = f"{type(exc).__name__}: {exc}"
        sample.error_stage = stage
        trace["error"] = sample.error
        if isinstance(exc, GenerationFailure):
            trace["messages"] = ModelMessagesTypeAdapter.dump_python(exc.messages, mode="json")
            sample.usage = trace["usage"] = asdict(exc.usage)
            sample.tools = tool_sequence(exc.messages)
    sample.generation_seconds = perf_counter() - start
    write_json(out / "traces" / f"{sample.id}.json", trace)


async def execute(sample, factory, client, base_url, bug):
    started = perf_counter()
    summary = await run(
        factory,
        module_id=sample.workspace.module_id,
        scope="module",
        base_url=base_url,
        client=client,
    )
    sample.execution_seconds += perf_counter() - started
    sample.run_ids[bug or "clean"] = summary.id
    statuses = {r.case_id: r.status for r in summary.results}
    if bug:
        sample.detections[bug] = detected(sample.clean, statuses)
    else:
        sample.clean_errors = {
            r.case_id: {
                "title": r.case_snapshot["title"],
                "status": r.status,
                "http_status": r.response["status"] if r.response else None,
                "error": r.error,
                "missing_vars": r.missing_vars,
                "failed_assertions": [a.message for a in r.assertion_results if not a.passed],
            }
            for r in summary.results
            if r.status != "pass"
        }
        sample.clean = statuses
        sample.facts = execution_facts(summary.results)


def analyze(sample, baseline):
    facts = dict(sample.facts)
    facts.update({key: facts[i] for key, i in sample.ids.items() if i in facts})
    drafts = [] if sample.error else sample.drafts
    seed_facts = {
        str(c.id): baseline.facts[str(base.id)]
        for c, base in zip(sample.workspace.seed, baseline.workspace.seed, strict=True)
    }
    matches, hits = assess(sample.task, drafts, sample.workspace.seed, facts, seed_facts)
    broken = [
        str(c.id)
        for base, c in zip(baseline.workspace.seed, sample.workspace.seed, strict=True)
        if baseline.clean[str(base.id)] == "pass" and sample.clean[str(c.id)] != "pass"
    ]
    ordinary = {d.key for d in sample.drafts if not d.is_prerequisite}
    ids = {d.key: sample.ids.get(d.key) for d in sample.drafts}
    row = {
        "id": sample.id,
        "task": sample.task.id,
        "repeat": sample.repeat,
        "targets": sample.task.bugs,
        "trace": f"traces/{sample.id}.json",
        "error": sample.error,
        "error_stage": sample.error_stage,
        "tools": sample.tools,
        "usage": sample.usage,
        "generation_seconds": sample.generation_seconds,
        "execution_seconds": sample.execution_seconds,
        "run_ids": sample.run_ids,
        "clean_errors": sample.clean_errors,
        "points": {p.id: p.kind for p in sample.task.points},
        "hits": sorted(hits),
        "matches": matches,
        "case_ids": sample.ids,
        "draft_status": {k: sample.clean.get(i, "error") for k, i in ids.items()},
        "detections": sample.detections,
        "broken": broken,
        "metrics": draft_metrics(ids, sample.clean, ordinary, matches),
    }
    row["issues"] = issues_for(row, sample.task)
    return row


async def batch(items, action, concurrency):
    sem = asyncio.Semaphore(concurrency)

    async def limited(item):
        async with sem:
            return await action(item)

    # Drain in-flight workspace runs before switching the shared SUT.
    results = await asyncio.gather(*(limited(x) for x in items), return_exceptions=True)
    for result in results:
        if isinstance(result, BaseException):
            raise result
    return results


def task_hash(task):
    sha = hashlib.sha256(task._source_bytes or task.model_dump_json(exclude={"seed"}).encode())
    sha.update(task.seed.read_bytes())
    return sha.hexdigest()


async def evaluate(
    *,
    factory,
    controller,
    client,
    base_url,
    generator,
    model,
    tasks,
    catalog,
    bugs,
    unavailable,
    repeat,
    concurrency,
    out,
):
    from qp.eval.report import render_report

    revision = await asyncio.to_thread(
        subprocess.run, ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    started = perf_counter()
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%S.%fZ")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError(f"result directory must be empty: {out}")
    (out / "traces").mkdir()
    try:
        health = await controller.configure(None)
        verify_catalog(catalog, health)
        response = await client.get(base_url.rstrip("/") + "/openapi.json")
        response.raise_for_status()
        document = response.json()

        async def prepare(pair):
            task, k = pair
            ws = await create_workspace(factory, task, document, base_url)
            sample = Sample(task, k, ws)
            if k:
                await generate(sample, factory, ReferenceGenerator() if k < 0 else generator, out)
            return sample

        first = 0 if model == "reference" else -1
        work = await batch(
            [(t, k) for t in tasks for k in range(first, repeat + 1)], prepare, concurrency
        )
        for bug in [None, *bugs]:
            if bug:
                await controller.configure(bug)

            async def perform(sample, selected=bug):
                await execute(sample, factory, client, base_url, selected)

            await batch(work, perform, concurrency)
    finally:
        if isinstance(controller, ComposeSut):
            await controller.configure(None, restore=True)
        else:
            await controller.configure(None)
    by_task = {s.task.id: s for s in work if s.repeat == 0}
    samples = [analyze(s, by_task[s.task.id]) for s in work if s.repeat > 0]
    baselines = [
        {"task": s.task.id, "clean": s.clean, "detections": s.detections, "run_ids": s.run_ids}
        for s in by_task.values()
    ]
    references = [analyze(s, by_task[s.task.id]) for s in work if s.repeat < 0]
    if references:
        write_lines(out / "reference.jsonl", references)
    failed = []
    for row in samples:
        if (
            row["error"]
            or len(row["hits"]) != len(row["points"])
            or row["broken"]
            or any(v != "pass" for v in row["draft_status"].values())
        ):
            failed.append(row["id"])
        for bug in set(row["targets"]).intersection(bugs):
            if not row["detections"].get(bug):
                failed.append(f"{row['id']}/{bug}")
    for base in baselines:
        if any(s != "pass" for s in base["clean"].values()):
            failed.append(base["task"] + "/seed")
    manifest = {
        "id": run_id,
        "model": model,
        "repeat": repeat,
        "git_sha": revision.stdout.strip(),
        "tasks": {t.id: task_hash(t) for t in tasks},
        "bugs": bugs,
        "unavailable": unavailable,
        "reference_failures": failed if model == "reference" else [],
        "duration_seconds": perf_counter() - started,
        "usage": {
            key: sum(s["usage"].get(key, 0) for s in samples)
            for key in ("requests", "input_tokens", "output_tokens")
        },
        "matrix": matrix(bugs, samples, baselines, model, references),
        "notes": {bug: catalog[bug].note for bug in bugs if catalog[bug].note},
    }
    write_lines(out / "samples.jsonl", samples)
    write_lines(out / "baseline.jsonl", baselines)
    write_json(out / "manifest.json", manifest)
    render_report(out)
    return int(model == "reference" and bool(failed or unavailable))
