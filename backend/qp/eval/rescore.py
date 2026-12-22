import asyncio
import json
import shutil
import subprocess
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.agent.drafts import DraftSet
from qp.config import Settings
from qp.db.session import make_engine
from qp.engine.models import CaseSpec
from qp.eval.executions import LEGACY_CATALOG, RunRecord, catalog_hash, recover
from qp.eval.facts import execution_facts
from qp.eval.pipeline import CLEAN, RECHECK, Sample, analyze, reference_failures, task_hash
from qp.eval.report import render_report
from qp.eval.results import read_run, write_json, write_lines
from qp.eval.tasks import ROOT
from qp.eval.workspace import Workspace


async def load_records(path, ids, factory):
    if path.exists():
        return [RunRecord.model_validate_json(line) for line in path.read_text().splitlines()]
    if factory:
        return await recover(factory, ids)
    engine = make_engine(Settings().eval_database_url)
    try:
        return await recover(async_sessionmaker(engine), ids)
    finally:
        await engine.dispose()


def restore_sample(source, task, row, runs):
    sample = Sample(task, row.get("repeat", 0), Workspace("", 0, task.seed_cases()))
    sample.run_ids = row["run_ids"]
    if sample.repeat:
        trace = json.loads((source / "traces" / f"{sample.id}.json").read_text())
        if "drafts" in trace:
            sample.drafts = DraftSet.model_validate(trace["drafts"]).drafts
        sample.ids = row["case_ids"]
        sample.unstable = row["unrepeatable"]
        for attr in (
            "error",
            "error_stage",
            "tools",
            "usage",
            "generation_seconds",
            "execution_seconds",
            "clean_errors",
            "recheck_errors",
            "detections",
            "indirect",
        ):
            setattr(sample, attr, row[attr])
    clean = runs[sample.run_ids[CLEAN]]
    recheck = runs[sample.run_ids[RECHECK]]
    sample.clean = {r.case_id: r.status for r in clean}
    if (
        set(sample.clean) != {r.case_id for r in recheck}
        or not set(sample.ids.values()) <= sample.clean.keys()
    ):
        raise ValueError(f"{sample.id}: incomplete execution records")
    sample.facts = execution_facts(clean)
    # Updates keep their seed position. Exclude inserted cases before pairing snapshots.
    updates = {
        str(d.target_case_id): d.case
        for d in sample.drafts
        if d.target_case_id and d.key in sample.ids
    }
    created = set(sample.ids.values()) - updates.keys()
    originals = [r for r in clean if r.case_id not in created]
    for seed, result in zip(sample.workspace.seed, originals, strict=True):
        case = CaseSpec.model_validate(result.case_snapshot)
        expected = updates.get(result.case_id, seed)
        if (
            str(case.id) != result.case_id
            or case.model_copy(update={"id": expected.id}) != expected
        ):
            raise ValueError(f"{sample.id}: seed snapshot mismatch for {seed.title}")
        seed.id = case.id
    return sample


async def restore_run(source, tasks, factory=None):
    """Re-analyze a finished run with the given task definitions, without executing anything."""
    manifest, samples, bases = read_run(source)
    definitions = {t.id: t for t in tasks}
    ref = source / "reference.jsonl"
    references = [json.loads(line) for line in ref.read_text().splitlines()] if ref.exists() else []
    ids = [
        row["run_ids"][key] for row in [*bases, *samples, *references] for key in (CLEAN, RECHECK)
    ]
    records = await load_records(source / "executions.jsonl", ids, factory)
    runs = {r.run_id: r.results for r in records}
    if set(ids) != runs.keys():
        raise ValueError("execution run ids do not match")

    def restore(row):
        return restore_sample(source, definitions[row["task"]], row, runs)

    baseline = {b["task"]: restore(b) for b in bases}

    def score(rows):
        return [analyze(restore(row), baseline[row["task"]]) for row in rows]

    return manifest, records, bases, score(samples), score(references)


async def rescore(source, out, tasks, factory=None):
    manifest = read_run(source)[0]
    fingerprint = catalog_hash()
    if manifest.get("catalog", LEGACY_CATALOG) != fingerprint:
        raise ValueError("catalog changed, cannot reuse detections")
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"result directory must be empty: {out}")
    definitions = {t.id: t for t in tasks}
    manifest, records, bases, samples, references = await restore_run(source, tasks, factory)
    manifest["tasks"] = {name: task_hash(definitions[name]) for name in manifest["tasks"]}
    manifest["catalog"] = fingerprint
    manifest["rescored"] = {
        "from": str(source),
        "git_sha": (
            await asyncio.to_thread(
                subprocess.check_output, ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
            )
        ).strip(),
        "at": datetime.now(UTC).isoformat(),
    }
    if manifest["model"] == "reference":
        manifest["reference_failures"] = reference_failures(samples, bases, manifest["bugs"])
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source / "traces", out / "traces")
    write_lines(
        out / "executions.jsonl", (r.model_dump() for r in sorted(records, key=lambda r: r.run_id))
    )
    write_lines(out / "baseline.jsonl", bases)
    write_lines(out / "samples.jsonl", samples)
    if references:
        write_lines(out / "reference.jsonl", references)
    write_json(out / "manifest.json", manifest)
    render_report(out)
