import pytest

from qp.eval.labels import export_labels, import_labels
from qp.eval.results import read_labels, save_label
from qp.eval.tasks import read_yaml
from qp.io.cases_yaml import yaml_format
from tests.unit.test_eval_review import result_dir

TASK = """\
id: t
module: account
seed: ../seed.yaml
instruction: 补测
points:
  - id: p
    kind: documented
    request: {method: POST, path: /accounts}
    basis: minimum=1
    expect: {status: 422}
reference: [{}]
"""
SEED = """\
service: shop
module: account
cases:
  - title: 注册
    method: POST
    path: /accounts
    body: {email: a@example.org}
"""


def task_dir(path):
    path.mkdir()
    (path / "t.yaml").write_text(TASK)
    (path.parent / "seed.yaml").write_text(SEED)
    return path


def test_confirmed_only(tmp_path):
    directory = result_dir(tmp_path / "run", False)
    labels = tmp_path / "labels.yaml"
    out = directory / "review.yaml"
    tasks = task_dir(tmp_path / "tasks")
    key = "t-r1/miss/p"
    save_label(labels, "run", "review", key, {"confirmed": False, "category": "编造预期"})
    export_labels(directory, out, labels, tasks)
    doc = read_yaml(out)
    (item,) = doc["issues"]
    assert item["id"] == key and not item["confirmed"]
    assert item["trace"] == "traces/t-r1.json" and item["tools"] == []
    assert item["event"] == "miss" and item["basis"] == "minimum=1"
    assert item["preclassified"] == "没用好上下文"
    assert item["evidence"] == {
        "point": {"request": "POST /accounts", "kind": "documented", "expect": "status=422"},
        "outcome": "断言不足（缺少断言）",
        "results": ["d: weak"],
    }
    assert import_labels(directory, out, labels) == 0
    assert "| 模型 | 没用好上下文 | 0 | 1 |" in (directory / "report.md").read_text()
    item.update(confirmed=True, category="未想到隐含场景", note="说明", suggested_by="codex")
    for field in ("id", "category"):
        old = item[field]
        item[field] = "bad"
        yaml_format().dump(doc, out)
        with pytest.raises(ValueError):
            import_labels(directory, out, labels)
        item[field] = old
    yaml_format().dump(doc, out)
    assert import_labels(directory, out, labels) == 1
    stored = read_labels(labels, "run")["review"][key]
    assert stored["suggested_by"] == "codex" and stored["confirmed"] is True
    assert "| 模型 | 未想到隐含场景 | 1 | 0 |" in (directory / "report.md").read_text()
    second = directory / "second.yaml"
    export_labels(directory, second, labels, tasks)
    assert read_yaml(second)["issues"] == []


def test_merge_refreshes_in_place(tmp_path):
    directory = result_dir(tmp_path / "run", False)
    labels = tmp_path / "labels.yaml"
    tasks = task_dir(tmp_path / "tasks")
    out = directory / "review.yaml"
    out.write_text(
        "run_id: run\nissues:\n  - id: t-r1/miss/p\n    category: 未想到隐含场景\n"
        "    note: 已核实\n    confirmed: false\n    suggested_by: codex\n"
    )
    with pytest.raises(FileExistsError):
        export_labels(directory, out, labels, tasks)
    assert export_labels(directory, out, labels, tasks, merge=out) == 1
    (item,) = read_yaml(out)["issues"]
    assert item["category"] == "未想到隐含场景" and item["note"] == "已核实"
    assert item["suggested_by"] == "codex" and item["confirmed"] is False
    assert item["evidence"]["point"]["kind"] == "documented"
    assert list(item)[-4:] == ["category", "note", "suggested_by", "confirmed"]
    other = tmp_path / "other.yaml"
    other.write_text("run_id: other\nissues: []\n")
    with pytest.raises(ValueError, match="run_id"):
        export_labels(directory, tmp_path / "fresh.yaml", labels, tasks, merge=other)


def test_report_maps_legacy_categories(tmp_path):
    from qp.eval.report import render_report

    directory = result_dir(tmp_path / "run", False)
    labels = tmp_path / "labels.yaml"
    save_label(
        labels, "run", "review", "t-r1/miss/p", {"confirmed": True, "category": "文档未说明"}
    )
    render_report(directory, labels)
    report = (directory / "report.md").read_text()
    assert "| 模型 | 未想到隐含场景 | 1 | 0 |" in report and "文档未说明" not in report


def test_migrate_carries_old_labels_unconfirmed(tmp_path):
    from qp.eval.labels import migrate_labels
    from tests.unit.test_eval_review import edit_manifest

    directory = result_dir(tmp_path / "run", False)
    edit_manifest(directory, rescored={"from_id": "old", "git_sha": "x"})
    labels = tmp_path / "labels.yaml"
    tasks = task_dir(tmp_path / "tasks")
    old = {
        "t-r1/weak/d/p": {"confirmed": True, "category": "未遵循上下文", "note": "缺断言"},
        "t-r1/miss/p": {"confirmed": True, "category": "文档未说明", "note": "没想到"},
        "t-r1/hedged/d/p": {"confirmed": True, "category": "未遵循上下文", "note": "没想到"},
        "t-r1/fail/gone": {"confirmed": True, "category": "模型编造预期"},
        "other-r1/miss/p": {"confirmed": True, "category": "评测规则误判"},
    }
    for key, value in old.items():
        save_label(labels, "old", "review", key, value)
    out = tmp_path / "review.yaml"
    count, unmatched = migrate_labels(directory, out, labels_path=labels, tasks=tasks)
    assert (count, unmatched) == (1, ["other-r1/miss/p", "t-r1/fail/gone"])
    (item,) = read_yaml(out)["issues"]
    assert item["id"] == "t-r1/miss/p" and item["confirmed"] is False
    # The point's own miss label wins over the merged draft-level one.
    assert item["category"] == "未想到隐含场景"
    assert item["note"] == "缺断言 / 没想到"
    # The same note under two merged labels appears once.
    assert item["suggested_by"] == "migrate: t-r1/weak/d/p, t-r1/miss/p, t-r1/hedged/d/p"
    with pytest.raises(ValueError, match="--from"):
        plain = result_dir(tmp_path / "plain", False)
        migrate_labels(plain, tmp_path / "x.yaml", labels_path=labels, tasks=tasks)
