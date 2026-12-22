import pytest

from qp.eval.labels import export_labels, import_labels
from qp.eval.results import read_labels, save_label
from qp.eval.tasks import read_yaml
from qp.io.cases_yaml import yaml_format
from tests.unit.test_eval_review import result_dir


def test_confirmed_only(tmp_path):
    directory = result_dir(tmp_path / "run", False)
    labels = tmp_path / "labels.yaml"
    out = directory / "review.yaml"
    key = "t-r1/miss/p"
    save_label(labels, "run", "review", key, {"confirmed": False, "category": "模型编造预期"})
    export_labels(directory, out, labels)
    doc = read_yaml(out)
    (item,) = doc["issues"]
    assert item["id"] == key and not item["confirmed"]
    assert item["trace"] == "traces/t-r1.json" and item["tools"] == []
    assert item["event"] == "miss" and item["basis"] == "minimum=1"
    assert item["preclassified"] == "未遵循上下文"
    assert import_labels(directory, out, labels) == 0
    assert "| 未遵循上下文 | 0 | 1 |" in (directory / "report.md").read_text()
    item.update(confirmed=True, category="文档未说明", note="说明", suggested_by="codex")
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
    assert "| 文档未说明 | 1 | 0 |" in (directory / "report.md").read_text()
    second = directory / "second.yaml"
    export_labels(directory, second, labels)
    assert read_yaml(second)["issues"] == []
