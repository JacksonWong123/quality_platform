from collections import defaultdict

from qp.eval.metrics import aggregate
from qp.eval.report import METRICS, ratio
from qp.eval.results import read_run


def point_rates(samples):
    observed = defaultdict(list)
    for s in samples:
        for point in s["points"]:
            observed[s["task"], point].append(point in s["hits"])
    return {key: sum(values) / len(values) for key, values in observed.items()}


def compare(a, b):
    first, left, _ = read_run(a)
    second, right, _ = read_run(b)
    lines = [f"# 配对比较 · {first['id']} → {second['id']}"]
    if first["tasks"] != second["tasks"]:
        lines.append("警告：任务或种子哈希不同。")
    old, new = point_rates(left), point_rates(right)
    lines += ["", "## 覆盖点变化", ""]
    for key in sorted(old.keys() & new.keys()):
        if old[key] != new[key]:
            trend = "上升" if new[key] > old[key] else "下降"
            lines.append(f"- {'/'.join(key)} {trend} {old[key]:.1%} → {new[key]:.1%}")
    counts = [aggregate(left), aggregate(right)]
    lines += ["", "## 指标变化", "", "| 指标 | A | B |", "|---|---:|---:|"]
    for title, key, total in METRICS:
        lines.append(
            "| " + title + " | " + " | ".join(ratio(c[key], c[total]) for c in counts) + " |"
        )
    for key in ("false_positives", "broken", "requests", "tokens"):
        lines.append(f"| {key} | {counts[0][key]} | {counts[1][key]} |")
    lines += [
        "",
        "## 检出矩阵变化",
        "",
        "| 开关 | A（仅已有 / 合计） | B（仅已有 / 合计） |",
        "|---|---|---|",
    ]
    for bug in sorted(first["matrix"].keys() | second["matrix"].keys()):
        cols = []
        for m in [first, second]:
            row = m["matrix"].get(bug)
            cols.append(f"{int(row['seed'])} / {row['hits']}/{row['repeats']}" if row else "—")
        lines.append(f"| {bug} | {' | '.join(cols)} |")
    return "\n".join(lines)
