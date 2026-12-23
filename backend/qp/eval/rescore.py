import asyncio
import json
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy.ext.asyncio import async_sessionmaker

from qp.agent.drafts import DraftSet
from qp.config import Settings
from qp.db.session import make_engine
from qp.engine.models import CaseSpec
from qp.eval.catalog import Bug, catalog_at, changed_bugs, definitions_of, load_catalog
from qp.eval.executions import LEGACY_CATALOG, RunRecord, recover
from qp.eval.facts import execution_facts
from qp.eval.metrics import matrix
from qp.eval.pipeline import CLEAN, RECHECK, Sample, analyze, reference_failures, task_hash
from qp.eval.report import render_report
from qp.eval.results import (
    SCORER_VERSION,
    provenance,
    read_run,
    settled,
    source_dirty,
    write_json,
    write_lines,
)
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
    changed = []

    def score(rows):
        scored = []
        for row in rows:
            sample = restore(row)
            if sample.repeat < 0:
                current = sample.task.reference_set(sample.workspace.seed).drafts
                if [d.model_dump() for d in current] != [d.model_dump() for d in sample.drafts]:
                    changed.append(sample.task.id)
            scored.append(analyze(sample, baseline[row["task"]]))
        return scored

    rows, refs = score(samples), score(references)
    # References edited since the run were not executed here; CI's live run checks them.
    manifest = manifest | {"stale_references": sorted(changed)}
    return manifest, records, bases, rows, refs


def legacy_catalog(manifest, recorded):
    """The catalog behind a manifest without definitions: a rescore recorded the hash of the
    catalog at its own commit, a run the one at the run's commit."""
    shas = [(manifest.get("rescored") or {}).get("git_sha"), manifest["git_sha"]]
    error = None
    for sha in filter(None, shas):
        try:
            return catalog_at(sha, recorded)
        except (ValueError, subprocess.CalledProcessError) as exc:
            # A hash mismatch, or a commit this clone does not have: try the next one.
            error = exc
    raise error


def stale_switches(manifest, catalog, allow):
    """Switches redefined since the run; refused unless the caller accepts losing them."""
    recorded = manifest.get("catalog", LEGACY_CATALOG)
    if recorded == catalog.fingerprint:
        return []
    if "catalog_definitions" in manifest:
        # Kept by runs and rescores since the switch-by-switch comparison was added.
        old = {name: Bug.model_validate(d) for name, d in manifest["catalog_definitions"].items()}
    else:
        old = legacy_catalog(manifest, recorded)
    stale = changed_bugs(old, catalog, manifest["bugs"])
    if stale and not allow:
        raise ValueError(
            "catalog changed, cannot reuse detections of "
            + ", ".join(stale)
            + "；加 --stale-bugs 把这些开关标为已失效后重评分"
        )
    return stale


def snapshot(source, into):
    """Copy a result directory to score, noting whether it is the committed version; the
    check runs before and after the copy so an edit made meanwhile counts as well."""
    before = source_dirty(source)
    shutil.copytree(source, into)
    return before or source_dirty(source)


async def rescore(source, out, tasks, factory=None, stale_bugs=False, origin=None):
    """`origin` is the provenance taken when the caller loaded the task definitions."""
    origin = origin or await asyncio.to_thread(provenance)
    catalog = load_catalog()
    if out.exists() and any(out.iterdir()):
        raise ValueError(f"result directory must be empty: {out}")
    with TemporaryDirectory() as scratch:
        copy = Path(scratch) / "source"
        unsaved = await asyncio.to_thread(snapshot, source, copy)
        # Without the archive, executions come back from the database, which no commit holds.
        archived = (copy / "executions.jsonl").exists()
        manifest = await scored(copy, out, tasks, catalog, factory, stale_bugs)
    manifest["rescored"] |= {
        "from": str(source),
        "executions": "archive" if archived else "database",
        "source_dirty": unsaved or not archived,
    }
    # What this command wrote is no input, wherever --out put it.
    end = await asyncio.to_thread(provenance, exclude=[out])
    manifest["rescored"] |= settled(origin, end)
    write_json(out / "manifest.json", manifest)
    render_report(out)


async def scored(source, out, tasks, catalog, factory, stale_bugs):
    """Score the run in `source` and write every file but the manifest and report."""
    manifest = read_run(source)[0]
    stale = stale_switches(manifest, catalog, stale_bugs)
    definitions = {t.id: t for t in tasks}
    manifest, records, bases, samples, references = await restore_run(source, tasks, factory)
    manifest["tasks"] = {name: task_hash(definitions[name]) for name in manifest["tasks"]}
    manifest["catalog"] = catalog.fingerprint
    now = datetime.now(UTC)
    # A rescored run gets its own id so labels confirmed on the source are not reused unseen.
    manifest["rescored"] = {"from_id": manifest["id"], "at": now.isoformat()}
    manifest["scorer_version"] = SCORER_VERSION
    manifest["id"] = now.strftime("%Y%m%dT%H%M%S.%fZ")
    manifest["stale_bugs"] = sorted({*manifest.get("stale_bugs", []), *stale})
    # Definitions the reused detections stay valid under, for the next rescore.
    manifest["catalog_definitions"] = definitions_of(catalog)
    # Notes only explain switches; show the current wording.
    manifest["notes"] = {
        b: catalog[b].note for b in manifest["bugs"] if b in catalog and catalog[b].note
    }
    edited = set(manifest["stale_references"])
    checked = samples if manifest["model"] == "reference" else references
    checked = [row for row in checked if row["task"] not in edited]
    live = [b for b in manifest["bugs"] if b not in manifest["stale_bugs"]]
    manifest["reference_failures"] = reference_failures(checked, bases, live)
    manifest["matrix"] = matrix(manifest["bugs"], samples, bases, manifest["model"], references)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source / "traces", out / "traces")
    write_lines(
        out / "executions.jsonl", (r.model_dump() for r in sorted(records, key=lambda r: r.run_id))
    )
    write_lines(out / "baseline.jsonl", bases)
    write_lines(out / "samples.jsonl", samples)
    if references:
        write_lines(out / "reference.jsonl", references)
    return manifest
