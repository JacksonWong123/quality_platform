import json
import random
from collections import Counter

from qp.eval.attribution import CATEGORIES, category_name
from qp.eval.metrics import aggregate
from qp.eval.results import read_labels, read_run, save_label
from qp.eval.tasks import ROOT

LABELS = ROOT / "evals/labels.yaml"
METRICS = (
    ("文档覆盖", "documented_hit", "documented"),
    ("推断覆盖", "implied_hit", "implied"),
    ("待确认准确率", "unspecified_hit", "unspecified"),
    ("待确认场景覆盖", "unspecified_seen", "unspecified"),
    ("稳定命中", "stable", "points"),
    ("重复率", "duplicates", "non_prerequisite"),
    ("可执行率", "executable", "drafts"),
)


def ratio(count, total):
    return f"{count}/{total} ({count / total:.1%})" if total else "—"


def render_report(directory, labels_path=LABELS):
    manifest, samples, _ = read_run(directory)
    counts = aggregate(samples)
    labels = read_labels(labels_path, manifest["id"])
    lines = [
        f"# AI 助手评测 · {manifest['model']}",
        "",
        f"运行 `{manifest['id']}`，提交 `{manifest['git_sha']}`，"
        f"每个任务重复 {manifest['repeat']} 次，耗时 {manifest['duration_seconds']:.1f} 秒。",
        "",
        "## 指标",
        "",
        "| 指标 | 结果 |",
        "|---|---:|",
    ]
    for title, key, total in METRICS:
        lines.append(f"| {title} | {ratio(counts[key], counts[total])} |")
    for title, key in [
        ("误报", "false_positives"),
        ("不可重复执行", "unrepeatable"),
        ("破坏已有用例", "broken"),
        ("模型请求", "requests"),
        ("Token", "tokens"),
    ]:
        lines.append(f"| {title} | {counts[key]} |")
    lines += [
        "",
        "## 任务明细",
        "",
        "| 样本 | 命中 | 误报 | 请求 | Token | 生成耗时（秒） | 执行耗时（秒） |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for s in samples:
        tokens = sum(s["usage"].get(k, 0) for k in ("input_tokens", "output_tokens"))
        lines.append(
            f"| [{s['id']}]({s['trace']}) | {len(s['hits'])}/{len(s['points'])} | "
            f"{s['metrics']['false_positives']} | {s['usage'].get('requests', 0)} | "
            f"{tokens} | {s['generation_seconds']:.2f} | {s.get('execution_seconds', 0):.2f} |"
        )
    lines += [
        "",
        "## 缺陷检出矩阵",
        "",
        "| 开关 | 仅已有 | 已有 + 草稿 | 间接检出 | 参考答案 | 新增检出 | 非目标任务 |",
        "|---|---|---|---|---|---|---|",
    ]
    for bug, row in manifest["matrix"].items():
        n = row["repeats"]
        reference = (
            ratio(row["reference"], row.get("reference_repeats", n))
            if row["reference"] is not None
            else "—"
        )
        indirect = f"{row['indirect']}/{n}" if row.get("indirect") else "—"
        lines.append(
            f"| {bug} | {'是' if row['seed'] else '否'} | {row['hits']}/{n} | {indirect} | "
            f"{reference} | "
            f"{'是' if row['added'] else '否'} | {', '.join(row['off_target']) or '—'} |"
        )
    for bug in manifest["unavailable"]:
        lines.append(f"| {bug} | 未运行 | 未运行 | — | 未运行 | — | — |")
    lines += [
        "",
        "「仅已有」：任一任务的种子用例检出。「新增检出」：某个任务加入草稿后检出，"
        "而该任务自己的种子没有检出。",
        "",
        "只有开关影响的接口（`bugs.yaml` 的 `endpoints` 和 `observed_at`）上的失败才算检出；"
        "「间接检出」：只有其他接口上的用例失败的重复次数，不计入其他各列。"
        "开关全部跑完后会再做一次无缺陷运行，届时不通过的用例记为「不可重复执行」，不参与检出。",
    ]
    if notes := manifest.get("notes"):
        lines += ["", *(f"- `{bug}`：{note}" for bug, note in notes.items())]
    confirmed = Counter()
    unconfirmed = Counter()
    details = []
    for s in samples:
        for i in s["issues"]:
            label = labels.get("review", {}).get(i["id"])
            if label and label.get("confirmed") is True:
                category = category_name(label["category"])
                confirmed[category] += 1
            else:
                category = category_name(i["category"])
                unconfirmed[category] += 1
            details.append(
                f"- [{i['id']}]({s['trace']}) · {category} · {i['basis']} · "
                f"{' → '.join(s['tools'] + ['输出'])}"
            )
    audits = labels.get("audit", {})
    lines += ["", "## 归因", "", "| 类别 | 已确认 | 仅预分类 |", "|---|---:|---:|"]
    lines.extend(f"| {c} | {confirmed[c]} | {unconfirmed[c]} |" for c in CATEGORIES)
    lines += [
        "",
        "## 失败条目",
        "",
        *(details or ["无。"]),
        "",
        "## 匹配器抽查",
        "",
        f"一致率 {ratio(sum(a['agree'] for a in audits.values()), len(audits))}",
    ]
    if manifest["reference_failures"]:
        lines += [
            "",
            "## 参考答案未通过",
            "",
            *("- " + key for key in manifest["reference_failures"]),
        ]
    (directory / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def review(directory, labels_path=LABELS, ask=input, show=print):
    manifest, samples, _ = read_run(directory)
    run_id = manifest["id"]
    existing = read_labels(labels_path, run_id).get("review", {})
    for s in samples:
        for issue in s["issues"]:
            if existing.get(issue["id"], {}).get("confirmed") is True:
                continue
            tools = " → ".join(s["tools"] + ["输出"])
            show(f"{issue['id']}  {issue['basis']}\n{s['trace']}  {tools}")
            show("  ".join(f"{n}. {c}" for n, c in enumerate(CATEGORIES, 1)))
            default = category_name(issue["category"])
            answer = ask(f"类别 [默认 {default}] ").strip()
            category = default if not answer else answer
            if answer.isdigit() and 1 <= int(answer) <= len(CATEGORIES):
                category = CATEGORIES[int(answer) - 1]
            if category not in CATEGORIES:
                raise ValueError(f"未知类别 {category}")
            save_label(
                labels_path,
                run_id,
                "review",
                issue["id"],
                {"category": category, "note": ask("备注 "), "confirmed": True},
            )
    render_report(directory, labels_path)


def audit(directory, n, seed, labels_path=LABELS, ask=input, show=print):
    manifest, samples, _ = read_run(directory)
    run_id = manifest["id"]
    existing = read_labels(labels_path, run_id).get("audit", {})
    candidates = [
        (s, m, f"{s['id']}/{m['draft']}/{m['point'] or '-'}/{m['result']}")
        for s in samples
        for m in s["matches"]
    ]
    selected = random.Random(seed).sample(candidates, min(n, len(candidates)))
    for s, m, key in selected:
        if key in existing:
            continue
        show(f"{key}  {m['basis']}\n{s['trace']}  {' → '.join(s['tools'] + ['输出'])}")
        trace = json.loads((directory / s["trace"]).read_text())
        draft = next(d for d in trace["drafts"]["drafts"] if d["key"] == m["draft"])
        show(json.dumps(draft, ensure_ascii=False, indent=2))
        answer = ask("同意匹配结果？[y/n] ").lower().strip()
        if answer not in ("y", "n"):
            raise ValueError("请输入 y 或 n")
        value = {"agree": answer == "y", "note": ask("备注 ")}
        if answer == "n":
            value["category"] = "评测规则误判"
        save_label(labels_path, run_id, "audit", key, value)
    render_report(directory, labels_path)
