import json

from pydantic import BaseModel, StrictBool

from qp.eval.attribution import CATEGORIES
from qp.eval.evidence import evidence_for, grouped
from qp.eval.report import LABELS, render_report
from qp.eval.results import dump_yaml_atomic, read_labels, read_run, save_labels
from qp.eval.tasks import TASKS, load_tasks, read_yaml
from qp.io.cases_yaml import yaml_format


class ReviewItem(BaseModel):
    id: str
    category: str | None = None
    note: str | None = None
    suggested_by: str | None = None
    confirmed: StrictBool


class Review(BaseModel):
    run_id: str
    issues: list[ReviewItem]


EDITABLE = ("category", "note", "suggested_by", "confirmed")


def carried_labels(merge, run_id):
    if merge is None:
        return {}
    doc = read_yaml(merge) or {}
    if doc.get("run_id") != run_id:
        raise ValueError(f"run_id mismatch in {merge}")
    return {item["id"]: item for item in doc.get("issues") or []}


def export_labels(directory, out, labels_path=LABELS, tasks=TASKS, merge=None):
    manifest, samples, _ = read_run(directory)
    existing = read_labels(labels_path, manifest["id"]).get("review", {})
    carried = carried_labels(merge, manifest["id"])
    by_task = {t.id: t for t in load_tasks(tasks)}
    seeds = {}
    issues = []
    for s in samples:
        pending = [i for i in grouped(s) if existing.get(i["id"], {}).get("confirmed") is not True]
        if not pending:
            continue
        if s["task"] not in by_task:
            raise ValueError(f"{s['id']}: unknown task {s['task']}")
        task = by_task[s["task"]]
        if task.id not in seeds:
            seeds[task.id] = task.seed_cases()
        trace = json.loads((directory / s["trace"]).read_text(encoding="utf-8"))
        drafts = (trace.get("drafts") or {}).get("drafts", [])
        for i in pending:
            item = dict(
                id=i["id"],
                event=i["event"],
                preclassified=i["category"],
                basis=i["basis"],
                tools=list(s["tools"]),
                trace=s["trace"],
                evidence=evidence_for(s, i, task, drafts, seeds[task.id]),
            )
            old = {"category": None, "note": None, "confirmed": False} | carried.get(i["id"], {})
            item |= {field: old[field] for field in EDITABLE if field in old}
            issues.append(item)
    doc = dict(run_id=manifest["id"], issues=issues)
    if merge is not None and out.resolve() == merge.resolve():
        dump_yaml_atomic(out, doc)
    else:
        with out.open("x", encoding="utf-8") as file:
            yaml_format().dump(doc, file)
    return len(issues)


def import_labels(directory, path, labels_path=LABELS):
    manifest, samples, _ = read_run(directory)
    review = Review.model_validate(read_yaml(path))
    if review.run_id != manifest["id"]:
        raise ValueError("run_id mismatch")
    ids = {i["id"] for s in samples for i in s["issues"]}
    updates = {}
    for item in review.issues:
        if item.id not in ids:
            raise ValueError(f"unknown or duplicate issue: {item.id}")
        ids.remove(item.id)
        if (item.confirmed or item.category) and item.category not in CATEGORIES:
            raise ValueError(f"{item.id}: invalid category {item.category}")
        if item.confirmed:
            updates[item.id] = item.model_dump(exclude={"id"}, exclude_none=True)
    if updates:
        save_labels(labels_path, review.run_id, "review", updates)
    render_report(directory, labels_path)
    return len(updates)
