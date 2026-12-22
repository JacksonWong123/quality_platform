from qp.eval.compare import compare
from qp.eval.report import audit, render_report, review
from qp.eval.results import read_labels, write_json, write_lines


def result_dir(path, hit):
    path.mkdir()
    (path / "traces").mkdir()
    trace = "traces/t-r1.json"
    write_json(path / trace, {"drafts": {"drafts": [{"key": "d", "case": {"title": "check"}}]}})
    write_json(
        path / "manifest.json",
        {
            "id": path.name,
            "model": "reference",
            "git_sha": "abcd",
            "repeat": 1,
            "duration_seconds": 1.5,
            "tasks": {"t": path.name},
            "matrix": {},
            "unavailable": [],
            "reference_failures": [],
        },
    )
    issue = {"event": "miss", "id": "t-r1/miss/p", "basis": "minimum=1", "category": "没用好上下文"}
    write_lines(
        path / "samples.jsonl",
        [
            {
                "id": "t-r1",
                "trace": trace,
                "issues": [] if hit else [issue],
                "tools": [],
                "generation_seconds": 0,
                "task": "t",
                "metrics": {"false_positives": 0},
                "usage": {},
                "broken": [],
                "points": {"p": "documented"},
                "hits": ["p"] if hit else [],
                "matches": [
                    {
                        "draft": "d",
                        "point": "p",
                        "result": "hit" if hit else "weak",
                        "basis": "minimum=1",
                    }
                ],
            }
        ],
    )
    write_lines(path / "baseline.jsonl", [])
    return path


def test_review_audit_compare(tmp_path):
    a = result_dir(tmp_path / "a", False)
    b = result_dir(tmp_path / "b", True)
    labels = tmp_path / "labels.yaml"
    render_report(a, labels)
    assert "(traces/t-r1.json)" in (a / "report.md").read_text()
    answers = iter(["", "已核实", "n", "规则过严"])

    def ask(_):
        return next(answers)

    review(a, labels, ask)
    audit(a, 20, 7, labels, ask)
    stored = read_labels(labels, "a")
    assert stored["review"]["t-r1/miss/p"]["category"] == "没用好上下文"
    assert next(iter(stored["audit"].values()))["category"] == "评测规则误判"
    report = (a / "report.md").read_text()
    assert "一致率 0/1" in report
    assert "警告" in compare(a, b)
    assert "t/p 上升 0.0% → 100.0%" in compare(a, b)
    assert "t/p 下降" in compare(b, a)


def test_report_explains_matrix_and_notes(tmp_path):
    import json

    run = result_dir(tmp_path / "run", True)
    manifest = json.loads((run / "manifest.json").read_text())
    row = {"seed": False, "hits": 0, "repeats": 1, "reference": 0, "added": False}
    manifest["matrix"] = {"reuse": row | {"off_target": []}}
    manifest["notes"] = {"reuse": "对应 U 点，按规则不可检出"}
    write_json(run / "manifest.json", manifest)
    render_report(run, tmp_path / "labels.yaml")
    report = (run / "report.md").read_text()
    assert "该任务自己的种子没有检出" in report
    assert "- `reuse`：对应 U 点，按规则不可检出" in report
    # Results written before the recheck existed have no indirect column data.
    assert "| reuse | 否 | 0/1 | — | 0/1 (0.0%) | 否 | — |" in report
    assert "| 不可重复执行 | 0 |" in report


def test_report_shows_indirect_and_unrepeatable(tmp_path):
    import json

    run = result_dir(tmp_path / "run", True)
    samples = [json.loads(line) for line in (run / "samples.jsonl").read_text().splitlines()]
    samples[0]["metrics"]["unrepeatable"] = 2
    write_lines(run / "samples.jsonl", samples)
    manifest = json.loads((run / "manifest.json").read_text())
    row = {"seed": False, "hits": 0, "repeats": 1, "reference": 0, "added": False}
    manifest["matrix"] = {"list_leak": row | {"off_target": [], "indirect": 1}}
    write_json(run / "manifest.json", manifest)
    render_report(run, tmp_path / "labels.yaml")
    report = (run / "report.md").read_text()
    assert "| 开关 | 仅已有 | 已有 + 草稿 | 间接检出 | 参考答案 | 新增检出 | 非目标任务 |" in report
    assert "| list_leak | 否 | 0/1 | 1/1 | 0/1 (0.0%) | 否 | — |" in report
    assert "| 不可重复执行 | 2 |" in report
    assert "`observed_at`" in report
