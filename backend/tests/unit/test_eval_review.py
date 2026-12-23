import json

import pytest

from qp.eval.compare import compare
from qp.eval.report import audit, render_report, review
from qp.eval.results import SCORER_VERSION, read_labels, write_json, write_lines


def sample_row(hit, repeat=1, task="t", state="valid", rows=1):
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
        "scenarios": {"p": "S"},
        "hits": ["p"] if hit else [],
        "outcomes": {"p": {"outcome": "hit" if hit else "insufficient", "detail": None}},
        "matches": [
            {
                "draft": "d" if i == 0 else f"d{i}",
                "point": "p",
                "result": "hit" if hit else "weak",
                "basis": "minimum=1",
            }
            for i in range(rows)
        ],
    }


def result_dir(path, hit, model="reference", repeats=(1,), tasks=None, rows=1):
    path.mkdir()
    (path / "traces").mkdir()
    hits = hit if isinstance(hit, list) else [hit]
    samples = [sample_row(h, r, rows=rows) for r, h in zip(repeats, hits, strict=True)]
    for row in samples:
        write_json(
            path / row["trace"],
            {
                "drafts": {
                    "drafts": [
                        {"key": m["draft"], "case": {"title": "check"}} for m in row["matches"]
                    ]
                }
            },
        )
    write_json(
        path / "manifest.json",
        {
            "id": path.name,
            "model": model,
            "git_sha": "abcd",
            "repeat": len(samples),
            "scorer_version": SCORER_VERSION,
            "duration_seconds": 1.5,
            "tasks": tasks or {"t": "hash"},
            "matrix": {},
            "unavailable": [],
            "reference_failures": [],
        },
    )
    write_lines(path / "samples.jsonl", samples)
    write_lines(path / "baseline.jsonl", [])
    return path


def audits(by="张三", kind="human", n=20):
    return {"audit": {f"k{i}": {"agree": True, "by": by, "kind": kind} for i in range(n)}}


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
    audit(a, 20, 7, " 张三 ", "human", labels, ask)
    stored = read_labels(labels, "a")
    assert stored["review"]["t-r1/miss/p"]["category"] == "没用好上下文"
    entry = next(iter(stored["audit"].values()))
    assert entry["category"] == "评测规则误判"
    assert (entry["by"], entry["kind"]) == ("张三", "human")
    report = (a / "report.md").read_text()
    assert "1/20 条，一致率 0/1 (0.0%)，抽查人 张三" in report
    # One match row is too few to audit 20: the run cannot be compared.
    assert "**结论：不可用**。模型运行可抽查的匹配结果只有 1 条，不足 20" in report


@pytest.mark.parametrize(
    "by,kind,message",
    [
        ("  ", "human", "抽查人"),
        ("Codex", "human", "AI 助手"),
        ("deepseek-chat", "human", "AI 助手"),
        ("张三", "robot", "human 或 agent"),
    ],
)
def test_audit_rejects_unusable_auditors(tmp_path, by, kind, message):
    run = result_dir(tmp_path / "run", True, model="model")
    with pytest.raises(ValueError, match=message):
        audit(run, 1, 0, by, kind, tmp_path / "labels.yaml", lambda _: "y")


def test_report_refuses_old_results(tmp_path):
    run = result_dir(tmp_path / "run", True)
    rows = [json.loads(line) for line in (run / "samples.jsonl").read_text().splitlines()]
    old = [{k: v for k, v in r.items() if k != "schema_version"} for r in rows]
    write_lines(run / "samples.jsonl", old)
    with pytest.raises(ValueError, match="rescore"):
        render_report(run, tmp_path / "labels.yaml")


def test_report_and_compare_refuse_another_scorer_version(tmp_path):
    old = result_dir(tmp_path / "old", True)
    new = result_dir(tmp_path / "new", True)
    edit_manifest(old, scorer_version=SCORER_VERSION - 1)
    with pytest.raises(ValueError, match="评分版本"):
        render_report(old, tmp_path / "labels.yaml")
    with pytest.raises(ValueError, match="rescore"):
        compare(old, new, tmp_path / "labels.yaml")
    manifest = json.loads((new / "manifest.json").read_text())
    del manifest["scorer_version"]
    write_json(new / "manifest.json", manifest)
    with pytest.raises(ValueError, match="评分版本"):
        render_report(new, tmp_path / "labels.yaml")


def test_trust_verdict(tmp_path):
    from qp.eval.metrics import trust

    run = result_dir(tmp_path / "run", True, model="model", rows=20)
    manifest = json.loads((run / "manifest.json").read_text())
    rows = [json.loads(line) for line in (run / "samples.jsonl").read_text().splitlines()]
    assert trust(manifest, rows, {})["verdict"] == "待人工抽查"
    assert trust(manifest, rows, audits(n=19))["verdict"] == "待人工抽查"
    human = audits()
    assert trust(manifest, rows, human)["verdict"] == "可用于对比"
    result = trust(manifest, rows, audits(by="Claude", kind="agent"))
    assert result["verdict"] == "不可用" and "抽查不是人工独立完成" in result["reasons"][0]
    # Entries without a declared kind, from before kinds were recorded, are not human.
    unrecorded = {"audit": {k: {"agree": True, "by": "张三"} for k in human["audit"]}}
    assert trust(manifest, rows, unrecorded)["verdict"] == "不可用"
    # Names are not guessed at: a surname containing "bot" is still a person.
    assert trust(manifest, rows, audits(by="Talbot"))["verdict"] == "可用于对比"
    failed = [dict(rows[0], sample_state="framework_failure")]
    assert trust(manifest, failed, human)["reasons"] == ["框架原因的生成失败 1 个"]
    unknown = [dict(rows[0], outcomes={str(i): {"outcome": "unknown"} for i in range(4)})]
    assert trust(manifest, unknown, human)["reasons"] == ["未判定的点 4 个，超过 3"]
    broken = dict(manifest, reference_failures=["t-r1"])
    assert trust(broken, rows, human)["reasons"] == ["参考答案自检未通过 1 项"]
    # A model run with fewer rows than the audit size cannot pass, whatever was audited.
    small = [dict(rows[0], matches=rows[0]["matches"][:1])]
    result = trust(manifest, small, audits(n=1))
    assert result["reasons"] == ["模型运行可抽查的匹配结果只有 1 条，不足 20"]
    failed_all = [dict(rows[0], matches=[], sample_state="model_failure")]
    assert trust(manifest, failed_all, {})["verdict"] == "不可用"
    # The reference corpus needs no matcher audit.
    assert trust(dict(manifest, model="reference"), small, {})["verdict"] == "可用于对比"
    # A rescore that read an edited or uncommitted source cannot be reproduced either.
    source = dict(manifest, rescored={"git_sha": "a", "dirty": False, "source_dirty": True})
    assert trust(source, rows, human)["reasons"] == [
        "重评分读取的来源结果与提交中的不一致或未提交，记录的提交无法复现"
    ]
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
    assert "| 文档场景 | 1/2 (50.0%) | 1/2 (50.0%) | 0/1 | 1 | 0 | — | 0 | 0 / 0 |" in report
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
    from qp.eval.results import save_labels

    a = result_dir(tmp_path / "a", True, model="model", rows=20)
    b = result_dir(tmp_path / "b", True, model="model", rows=20)
    labels = tmp_path / "labels.yaml"
    save_labels(labels, "a", "audit", audits()["audit"])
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


def test_agent_audits_are_kept_apart_from_human_ones(tmp_path):
    run = result_dir(tmp_path / "run", True, model="model", rows=20)
    labels = tmp_path / "labels.yaml"
    audit(run, 1, 0, "Claude", "agent", labels, lambda q: "y" if "同意" in q else "")
    asked = []

    def ask(question):
        asked.append(question)
        return "y" if "同意" in question else ""

    # The same seed asks the human about the row the assistant already saw.
    audit(run, 20, 0, "张三", "human", labels, ask)
    assert sum("同意" in q for q in asked) == 20
    stored = read_labels(labels, "run")
    assert len(stored["audit"]) == 20 and len(stored["agent_audit"]) == 1
    report = (run / "report.md").read_text()
    assert "**结论：可用于对比**" in report
    assert "另有 AI 助手抽查 1 条，不计入" in report


def test_report_says_whether_placeholder_assertions_were_checked(tmp_path):
    run = result_dir(tmp_path / "run", [True, True], model="model", repeats=(1, 2))
    rows = [json.loads(line) for line in (run / "samples.jsonl").read_text().splitlines()]
    render_report(run, tmp_path / "labels.yaml")
    assert "| 占位符断言（模型草稿） | 本轮未触发 |" in (run / "report.md").read_text()
    checks = [
        {"draft": "ok", "check": "verified"},
        {"draft": "wrong", "check": "failed"},
        {"draft": "skipped", "check": "unexecuted"},
        {"draft": "status-only", "check": "unused"},
    ]
    rows[0]["placeholder_checks"] = checks
    write_lines(run / "samples.jsonl", rows)
    render_report(run, tmp_path / "labels.yaml")
    assert (
        "| 占位符断言（模型草稿） | 已验证 1 条；未通过 1 条，需核对：t-r1/wrong；"
        "未执行 1 条；覆盖点不要求该字段 1 条 |" in (run / "report.md").read_text()
    )
    # Drafts were written but none could check the chain: not the same as none written.
    rows[0]["placeholder_checks"] = checks[2:]
    write_lines(run / "samples.jsonl", rows)
    render_report(run, tmp_path / "labels.yaml")
    assert (
        "| 占位符断言（模型草稿） | 已验证 0 条；未执行 1 条；覆盖点不要求该字段 1 条 |"
        in (run / "report.md").read_text()
    )


def test_report_and_compare_show_deduplicated_and_open_coverage(tmp_path):
    dirs = []
    for name, hits in (("a", (True, False)), ("b", (True, True))):
        run = result_dir(tmp_path / name, True)
        rows = [sample_row(hits[0]), sample_row(hits[1], task="order-open")]
        write_lines(run / "samples.jsonl", rows)
        dirs.append(run)
    labels = tmp_path / "labels.yaml"
    render_report(dirs[0], labels)
    report = (dirs[0] / "report.md").read_text()
    # One scenario in two tasks: half the points are hit, but the scenario is covered.
    assert "| 文档场景 | 1/2 (50.0%) | 1/1 (100.0%) | 1/2 |" in report
    assert "其中开放任务 `order-open`：0/1 (0.0%)" in report
    text = compare(*dirs, labels)
    assert "| 文档场景 | 1/2 (50.0%) | 2/2 (100.0%) | 1/1 (100.0%) | 1/1 (100.0%) |" in text
    assert "其中开放任务 `order-open`：0/1 (0.0%) → 1/1 (100.0%)" in text
    # A run without the open task says nothing about it.
    only = result_dir(tmp_path / "only", True)
    render_report(only, labels)
    assert "order-open" not in (only / "report.md").read_text()
