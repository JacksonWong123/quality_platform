from pydantic import BaseModel, StrictBool

from qp.eval.attribution import CATEGORIES
from qp.eval.report import LABELS, render_report
from qp.eval.results import read_labels, read_run, save_labels
from qp.eval.tasks import read_yaml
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


def export_labels(directory, out, labels_path=LABELS):
    manifest, samples, _ = read_run(directory)
    existing = read_labels(labels_path, manifest["id"]).get("review", {})
    issues = [
        dict(
            id=i["id"],
            event=i["event"],
            preclassified=i["category"],
            basis=i["basis"],
            tools=list(s["tools"]),
            trace=s["trace"],
            category=None,
            note=None,
            confirmed=False,
        )
        for s in samples
        for i in s["issues"]
        if existing.get(i["id"], {}).get("confirmed") is not True
    ]
    with out.open("x", encoding="utf-8") as file:
        yaml_format().dump(dict(run_id=manifest["id"], issues=issues), file)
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
