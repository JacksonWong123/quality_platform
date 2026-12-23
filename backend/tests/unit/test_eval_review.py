import json

import pytest

from qp.eval.compare import compare
from qp.eval.report import audit, render_report, review
from qp.eval.results import read_labels, save_label, write_json, write_lines


def sample_row(hit, repeat=1, task="t", state="valid"):
    sample_id = f"{task}-r{repeat}"
    issue = {
        "event": "miss",
        "id": f"{sample_id}/miss/p",
        "key": "p",
        "basis": "minimum=1",
        "category": "没用好上下文",
        "outcome": "insufficient",
        "detail": "weak",
    }
    return {
        "schema_version": 2,
        "id": sample_id,
        "task": task,
        "repeat": repeat,
        "trace": f"traces/{sample_id}.json",
        "sample_state": state,
        "error": None,
        "issues": [] if hit else [issue],
        "tools": [],
        "generation_seconds": 0,
        "metrics": {"false_positives": 0, "non_prerequisite": 1, "duplicates": 0},
        "usage": {"requests": 1, "input_tokens": 10, "output_tokens": 5},
        "broken": [],
        "points": {"p": "documented"},
        "hits": ["p"] if hit else [],
        "outcomes": {"p": {"outcome": "hit" if hit else "insufficient", "detail": None}},
        "matches": [
            {"draft": "d", "point": "p", "result": "hit" if hit else "weak", "basis": "minimum=1"}
        ],
    }


def result_dir(path, hit, model="reference", repeats=(1,), tasks=None):
    path.mkdir()
    (path / "traces").mkdir()
    hits = hit if isinstance(hit, list) else [hit]
    rows = [sample_row(h, r) for r, h in zip(repeats, hits, strict=True)]
    for row in rows:
        write_json(
            path / row["trace"],
            {"drafts": {"drafts": [{"key": "d", "case": {"title": "check"}}]}},
        )
    write_json(
        path / "manifest.json",
        {
            "id": path.name,
            "model": model,
            "git_sha": "abcd",
            "repeat": len(rows),
            "duration_seconds": 1.5,
            "tasks": tasks or {"t": "hash"},
            "matrix": {},
            "unavailable": [],
            "reference_failures": [],
        },
    )
    write_lines(path / "samples.jsonl", rows)
    write_lines(path / "baseline.jsonl", [])
    return path


def edit_manifest(directory, **values):
    manifest = json.loads((directory / "manifest.json").read_text())
    manifest.update(values)
    write_json(directory / "manifest.json", manifest)


def test_review_and_audit_record_labels(tmp_path):
    a = result_dir(tmp_path / "a", False, model="model")
    labels = tmp_path / "labels.yaml"
    render_report(a, labels)
    assert "(traces/t-r1.json)" in (a / "report.md").read_text()
    answers = iter(["", "已核实", "n", "规则过严"])

    def ask(_):
        return next(answers)

    review(a, labels, ask)
    audit(a, 20, 7, "张三", labels, ask)
    stored = read_labels(labels, "a")
    assert stored["review"]["t-r1/miss/p"]["category"] == "没用好上下文"
    entry = next(iter(stored["audit"].values()))
    assert entry["category"] == "评测规则误判" and entry["by"] == "张三"
    report = (a / "report.md").read_text()
    assert "1/1 条，一致率 0/1 (0.0%)，抽查人 张三" in report
    assert "**结论：可用于对比**" in report


def test_report_refuses_old_results(tmp_path):
    run = result_dir(tmp_path / "run", True)
    rows = [json.loads(line) for line in (run / "samples.jsonl").read_text().splitlines()]
    old = [{k: v for k, v in r.items() if k != "schema_version"} for r in rows]
    write_lines(run / "samples.jsonl", old)
    with pytest.raises(ValueError, match="rescore"):
        render_report(run, tmp_path / "labels.yaml")


def test_trust_verdict(tmp_path):
    from qp.eval.metrics import trust

    run = result_dir(tmp_path / "run", True, model="model")
    manifest = json.loads((run / "manifest.json").read_text())
    rows = [json.loads(line) for line in (run / "samples.jsonl").read_text().splitlines()]
    assert trust(manifest, rows, {})["verdict"] == "待人工抽查"
    human = {"audit": {"x": {"agree": True, "by": "张三"}}}
    assert trust(manifest, rows, human)["verdict"] == "可用于对比"
    claude = {"audit": {"x": {"agree": True, "by": "Claude"}}}
    result = trust(manifest, rows, claude)
    assert result["verdict"] == "不可用" and "抽查不是人工独立完成" in result["reasons"][0]
    unrecorded = {"audit": {"x": {"agree": True}}}
    assert trust(manifest, rows, unrecorded)["verdict"] == "不可用"
    failed = [dict(rows[0], sample_state="framework_failure")]
    assert trust(manifest, failed, human)["reasons"] == ["框架原因的生成失败 1 个"]
    unknown = [dict(rows[0], outcomes={str(i): {"outcome": "unknown"} for i in range(4)})]
    assert trust(manifest, unknown, human)["reasons"] == ["未判定的点 4 个，超过 3"]
    broken = dict(manifest, reference_failures=["t-r1"])
    assert trust(broken, rows, human)["reasons"] == ["参考答案自检未通过 1 项"]
    for agent in ("Codex", "gpt-5", "Claude Code", "copilot"):
        audited = {"audit": {"x": {"agree": True, "by": agent}}}
        assert trust(manifest, rows, audited)["verdict"] == "不可用", agent
    # A model run with nothing to audit cannot pass the audit gate.
    failed_all = [dict(rows[0], matches=[], sample_state="model_failure")]
    result = trust(manifest, failed_all, {})
    assert result["verdict"] == "不可用" and result["reasons"] == ["模型运行没有可抽查的匹配结果"]
    # The reference corpus needs no matcher audit.
    assert trust(dict(manifest, model="reference"), rows, {})["verdict"] == "可用于对比"
    confirmed = {
        "review": {"t-r1/miss/p": {"confirmed": True, "category": "评测规则误判"}},
        **human,
    }
    assert trust(manifest, [sample_row(False)], confirmed)["non_model"] == 1


def test_report_sections(tmp_path):
    run = result_dir(tmp_path / "run", [True, False], repeats=(1, 2))
    row = {"seed": False, "hits": 1, "repeats": 2, "reference": 2, "added": True}
    edit_manifest(
        run,
        matrix={
            "reuse": row | {"off_target": [], "added_hits": 1, "indirect": 1},
            "seeded": row | {"seed": True, "off_target": ["x"], "added_hits": 0},
            "aimless": row | {"off_target": [], "added_hits": 0, "targeted": False},
        },
        notes={"reuse": "对应 U 点"},
    )
    render_report(run, tmp_path / "labels.yaml")
    report = (run / "report.md").read_text()
    assert report.index("## 可信度") < report.index("## 场景覆盖") < report.index("## 缺陷检出")
    assert "| 文档场景 | 1/2 (50.0%) | 0/1 | 1 | 0 | — | 0 | 0 / 0 |" in report
    assert "草稿新增检出：1/2 (50.0%)" in report
    assert "| reuse | 否 | 1/2 | 2/2 | 对应 U 点；间接检出 1/2 |" in report
    assert "| seeded | 是 | 0/2 | 2/2 | 非目标任务 x |" in report
    assert "| aimless | 否 | 0/2 | 2/2 | 没有任务以它为目标，不计入草稿新增检出 |" in report
    assert "| 误报（无缺陷环境下断言失败） | 0/2 (0.0%) |" in report
    assert "| 模型 | 没用好上下文 | 0 | 1 |" in report
    assert "可执行率" not in report


def test_compare_threshold_and_task_hash(tmp_path):
    a = result_dir(tmp_path / "a", [False, False, False], repeats=(1, 2, 3))
    b = result_dir(tmp_path / "b", [True, True, False], repeats=(1, 2, 3))
    c = result_dir(tmp_path / "c", [True, False, False], repeats=(1, 2, 3))
    labels = tmp_path / "labels.yaml"
    text = compare(a, b, labels)
    assert "- t/p 0/3 → 2/3（上升）" in text
    assert "噪声范围内（变化 1 次）0 个" in text
    text = compare(a, c, labels)
    assert "无。" in text and "噪声范围内（变化 1 次）1 个：t/p 0/3 → 1/3" in text
    assert "不可用于结论" not in text
    d = result_dir(tmp_path / "d", [True], tasks={"t": "other"})
    with pytest.raises(ValueError, match="rescore"):
        compare(a, d, labels)
    assert "警告：两边的任务定义不同：t" in compare(a, d, labels, allow_task_diff=True)
    edit_manifest(b, reference_failures=["t-r1"])
    assert "**不可用于结论**：B" in compare(a, b, labels)


def test_compare_marks_pending_audit(tmp_path):
    a = result_dir(tmp_path / "a", True, model="model")
    b = result_dir(tmp_path / "b", True, model="model")
    labels = tmp_path / "labels.yaml"
    save_label(labels, "a", "audit", "k", {"agree": True, "by": "张三"})
    text = compare(a, b, labels)
    assert "注意：B 的可信度为「待人工抽查」" in text and "注意：A" not in text


def test_compare_drops_switches_stale_on_either_side(tmp_path):
    a = result_dir(tmp_path / "a", True)
    b = result_dir(tmp_path / "b", True)
    row = {"seed": False, "hits": 1, "added_hits": 1, "repeats": 1, "reference": 1}
    matrix = {"kept": row | {"off_target": []}, "redefined": row | {"off_target": []}}
    edit_manifest(a, matrix=matrix, stale_bugs=["redefined"])
    edit_manifest(b, matrix=matrix)
    text = compare(a, b, tmp_path / "labels.yaml")
    assert "草稿新增检出：1/1 (100.0%) → 1/1 (100.0%)" in text
    assert "| redefined（已失效，不参与对比） |" in text


def test_compare_does_not_pair_different_repeat_counts(tmp_path):
    a = result_dir(tmp_path / "a", [True])
    b = result_dir(tmp_path / "b", [True, True, True], repeats=(1, 2, 3))
    text = compare(a, b, tmp_path / "labels.yaml")
    assert "上升" not in text
    assert "重复次数不同、未比较 1 个：t/p 1/1 → 3/3" in text
