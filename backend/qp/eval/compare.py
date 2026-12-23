from collections import defaultdict

from qp.eval.metrics import (
    OPEN_TASK,
    UNUSABLE,
    USABLE,
    added_detection,
    cost,
    coverage,
    open_coverage,
    quality,
    trust,
)
from qp.eval.report import KIND_NAMES, LABELS, ratio
from qp.eval.results import read_current, read_labels

# Out of three repeats, a change of one hit is within noise.
THRESHOLD = 2


def point_hits(samples):
    """Hits and repeats of every (task, point)."""
    observed = defaultdict(lambda: [0, 0])
    for s in samples:
        for point in s["points"]:
            observed[s["task"], point][0] += s["outcomes"][point]["outcome"] == "hit"
            observed[s["task"], point][1] += 1
    return observed


def task_differences(first, second):
    a, b = first["tasks"], second["tasks"]
    return sorted(name for name in a.keys() | b.keys() if a.get(name) != b.get(name))


def compare(a, b, labels_path=LABELS, allow_task_diff=False):
    runs = []
    for directory in (a, b):
        manifest, samples, _ = read_current(directory)
        labels = read_labels(labels_path, manifest["id"])
        runs.append((manifest, samples, trust(manifest, samples, labels)))
    (first, left, left_trust), (second, right, right_trust) = runs
    lines = [f"# 配对比较 · {first['id']} → {second['id']}", ""]
    if differing := task_differences(first, second):
        message = "两边的任务定义不同：" + "、".join(differing)
        if not allow_task_diff:
            raise ValueError(message + "。先用 qp eval rescore 按同一套任务重评分两边。")
        lines += [f"警告：{message}，覆盖点的变化可能来自任务改动。", ""]
    for side, result in (("A", left_trust), ("B", right_trust)):
        if result["verdict"] == UNUSABLE:
            lines.append(
                f"**不可用于结论**：{side} 的可信度为「不可用」（{'；'.join(result['reasons'])}）。"
            )
        elif result["verdict"] != USABLE:
            lines.append(f"注意：{side} 的可信度为「{result['verdict']}」。")
    old, new = point_hits(left), point_hits(right)
    changed, noise, unpaired = [], [], []
    for key in sorted(old.keys() & new.keys()):
        (x, n), (y, m) = old[key], new[key]
        text = f"{'/'.join(key)} {x}/{n} → {y}/{m}"
        if n != m:
            # Hit counts out of different repeat counts are not comparable.
            unpaired.append(text)
            continue
        if x == y:
            continue
        if abs(y - x) >= THRESHOLD:
            changed.append(f"- {text}（{'上升' if y > x else '下降'}）")
        else:
            noise.append(text)
    lines += [
        "",
        f"## 覆盖点变化（命中次数变化 ≥{THRESHOLD}）",
        "",
        *(changed or ["无。"]),
        "",
        f"噪声范围内（变化 1 次）{len(noise)} 个" + (f"：{'，'.join(noise)}" if noise else "。"),
    ]
    if unpaired:
        lines += ["", f"重复次数不同、未比较 {len(unpaired)} 个：{'，'.join(unpaired)}"]
    covered = [coverage(left), coverage(right)]
    lines += ["", "## 场景覆盖", ""]
    lines += [
        "| 场景 | A 命中 | B 命中 | A 去重后命中 | B 去重后命中 | A 每次都中 | B 每次都中 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for kind, name in KIND_NAMES.items():
        c, d = covered[0][kind], covered[1][kind]
        lines.append(
            f"| {name} | {ratio(c['hit'], c['total'])} | {ratio(d['hit'], d['total'])} | "
            f"{ratio(c['scenario_hits'], c['scenarios'])} | "
            f"{ratio(d['scenario_hits'], d['scenarios'])} | "
            f"{c['stable']}/{c['points']} | {d['stable']}/{d['points']} |"
        )
    opened = [open_coverage(left), open_coverage(right)]
    if any(total for _, total in opened):
        lines += ["", f"其中开放任务 `{OPEN_TASK}`：" + " → ".join(ratio(*o) for o in opened)]
    lines += ["", "## 缺陷检出", ""]
    # A switch stale on either side is left out of both, so the ratios share a denominator.
    stale = set(first.get("stale_bugs", [])) | set(second.get("stale_bugs", []))
    detected = (ratio(*added_detection(m, stale)) for m in (first, second))
    lines.append("草稿新增检出：" + " → ".join(detected))
    lines += ["", "| 开关 | A 种子 / 草稿新增 | B 种子 / 草稿新增 |", "|---|---|---|"]
    for bug in sorted(first["matrix"].keys() | second["matrix"].keys()):
        cols = []
        for m in (first, second):
            row = m["matrix"].get(bug)
            added = row and row.get("added_hits", 0 if row["seed"] else row["hits"])
            cols.append(
                f"{'是' if row['seed'] else '否'} / {added}/{row['repeats']}" if row else "—"
            )
        suffix = "（已失效，不参与对比）" if bug in stale else ""
        lines.append(f"| {bug}{suffix} | {' | '.join(cols)} |")
    drafts = [quality(left), quality(right)]
    lines += ["", "## 草稿质量", "", "| 指标 | A | B |", "|---|---:|---:|"]
    for title, key, total in (
        ("非前置草稿", "non_prerequisite", None),
        ("误报", "false_positives", "non_prerequisite"),
        ("跳过或出错（按根因）", "skipped", None),
        ("重复", "duplicates", "non_prerequisite"),
        ("不可重复执行", "unrepeatable", None),
        ("破坏已有用例", "broken", None),
    ):
        cells = [ratio(c[key], c[total]) if total else str(c[key]) for c in drafts]
        lines.append(f"| {title} | {' | '.join(cells)} |")
    spent = [cost(left), cost(right)]
    lines += ["", "## 成本", "", "| 指标 | A | B |", "|---|---:|---:|"]
    for title, key in (
        ("模型请求", "requests"),
        ("输入 Token", "input_tokens"),
        ("输出 Token", "output_tokens"),
    ):
        lines.append(f"| {title} | {spent[0][key]} | {spent[1][key]} |")
    return "\n".join(lines)
