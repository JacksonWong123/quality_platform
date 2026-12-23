import json
import random
import re
from collections import Counter

from qp.eval.attribution import CATEGORIES, OWNERS, category_name
from qp.eval.evidence import grouped
from qp.eval.metrics import (
    AUDIT_SIZE,
    OPEN_TASK,
    UNKNOWN_LIMIT,
    USABLE,
    added_detection,
    cost,
    coverage,
    open_coverage,
    quality,
    trust,
)
from qp.eval.results import read_current, read_labels, save_label
from qp.eval.tasks import ROOT

LABELS = ROOT / "evals/labels.yaml"
KIND_NAMES = {"documented": "文档场景", "implied": "隐含场景", "unspecified": "待确认场景"}
STATE_NAMES = {
    "valid": "有效",
    "model_failure": "生成失败（模型）",
    "framework_failure": "生成失败（框架）",
}


def ratio(count, total):
    return f"{count}/{total} ({count / total:.1%})" if total else "—"


def placeholder_text(checks):
    if not checks:
        return "本轮未触发"
    parts = [f"已验证 {len(checks.get('verified', []))} 条"]
    if failed := checks.get("failed"):
        parts.append(f"未通过 {len(failed)} 条，需核对：" + "、".join(failed))
    if skipped := checks.get("unexecuted"):
        parts.append(f"未执行 {len(skipped)} 条")
    if unused := checks.get("unused"):
        parts.append(f"覆盖点不要求该字段 {len(unused)} 条")
    return "；".join(parts)


def trust_section(result):
    audit = (
        "参考答案运行，不需要抽查"
        if result["audit_exempt"]
        else f"{result['audited']}/{result['audit_required']} 条，一致率 "
        f"{ratio(result['agree'], result['audited'])}，抽查人 "
        + ("、".join(result["auditors"]) or "—")
    ) + (
        f"；另有 AI 助手抽查 {result['agent_audited']} 条，不计入"
        if result["agent_audited"]
        else ""
    )
    failures = result["reference_failures"]
    stale = result["stale_references"]
    lines = [
        "## 可信度",
        "",
        f"**结论：{result['verdict']}**"
        + (f"。{'；'.join(result['reasons'])}" if result["reasons"] else ""),
        "",
        "| 检查 | 结果 |",
        "|---|---|",
        f"| 有效样本 | {result['valid']}/{result['samples']} |",
        "| 生成失败（模型 / 框架） | "
        f"{result['model_failures']} / {result['framework_failures']} |",
        f"| 未判定的点（上限 {UNKNOWN_LIMIT}） | {result['unknown']} |",
        "| 参考答案自检 | "
        + ("通过" if not failures else "未通过：" + "、".join(failures))
        + (
            f"（{len(stale)} 个任务的参考答案在运行后改过，未重跑，由 CI 的 eval-reference 验证："
            + "、".join(stale)
            + "）"
            if stale
            else ""
        )
        + " |",
        f"| 匹配器抽查 | {audit} |",
        f"| 已确认的非模型条目 | {result['non_model']} |",
        f"| 占位符断言（模型草稿） | {placeholder_text(result['placeholders'])} |",
        "",
        f"「{USABLE}」要求：框架原因的生成失败为 0，未判定的点不超过 {UNKNOWN_LIMIT} 个，"
        f"参考答案自检通过，匹配器抽查由人工完成（模型运行至少 {AUDIT_SIZE} 条）。"
        "占位符断言一行只作记录，统计请求和 json_eq 都用了占位符的草稿：命中的覆盖点要求"
        "这条 json_eq 所断言的字段，算已验证（渲染后的期望参与了判定）；这样的覆盖点匹配到了"
        "却没有命中，算未通过，要人工核对是模型写错还是评分链路有误；其余是未执行，"
        "或匹配到的覆盖点不要求该字段、验证不到评分链路。",
    ]
    return lines


def coverage_section(rows, opened):
    lines = [
        "## 场景覆盖",
        "",
        "按「点 × 重复」计数。「每次都中」按点计。「去重后命中」按「场景 × 重复」计："
        "不同任务里请求和预期都相同的点算一个场景，任何一个任务命中就算命中。",
        "",
        "| 场景 | 命中 | 去重后命中 | 每次都中 | 断言不足 | 预期错误 | 未标待确认 | 未起草 "
        "| 未执行 / 未判定 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for kind, name in KIND_NAMES.items():
        c = rows[kind]
        lines.append(
            f"| {name} | {ratio(c['hit'], c['total'])} | "
            f"{ratio(c['scenario_hits'], c['scenarios'])} | {c['stable']}/{c['points']} | "
            f"{c['insufficient']} | {c['wrong']} | "
            f"{c['unflagged'] if kind == 'unspecified' else '—'} | {c['undrafted']} | "
            f"{c['unexecuted']} / {c['unknown']} |"
        )
    if opened[1]:
        lines += ["", f"其中开放任务 `{OPEN_TASK}`：{ratio(*opened)}，指令没有点名要测的内容。"]
    lines += [
        "",
        "「断言不足」：起草了，但缺少状态码或关键字段（含只标了待确认），"
        "或者断言写对了、但无缺陷环境的实际状态码不同，请求没有达到该场景。"
        "「预期错误」：断言了错误状态码，待确认场景里猜了状态码也算。"
        "「未执行」：草稿被跳过或出错，没有执行事实。",
    ]
    return lines


def detection_section(manifest):
    added, total = added_detection(manifest)
    stale = set(manifest.get("stale_bugs", []))
    lines = [
        "## 缺陷检出",
        "",
        f"草稿新增检出：{ratio(added, total)}"
        "（有任务以它为目标、种子用例都没检出的开关中，目标任务的草稿检出的「开关 × 重复」）",
        "",
        "| 开关 | 种子已检出 | 草稿新增 | 参考答案 | 说明 |",
        "|---|---|---:|---:|---|",
    ]
    notes = manifest.get("notes", {})
    for bug, row in manifest["matrix"].items():
        n = row["repeats"]
        reference = (
            f"{row['reference']}/{row.get('reference_repeats', n)}"
            if row["reference"] is not None
            else "—"
        )
        remarks = [notes[bug]] if bug in notes else []
        if row.get("indirect"):
            remarks.append(f"间接检出 {row['indirect']}/{n}")
        if row["off_target"]:
            remarks.append("非目标任务 " + ", ".join(row["off_target"]))
        if row.get("targeted") is False:
            remarks.insert(0, "没有任务以它为目标，不计入草稿新增检出")
        if bug in stale:
            remarks.insert(0, "开关定义已变，检出已失效，不参与对比")
        added_hits = row.get("added_hits", row["hits"] if not row["seed"] else 0)
        lines.append(
            f"| {bug} | {'是' if row['seed'] else '否'} | {added_hits}/{n} | {reference} | "
            f"{'；'.join(remarks) or '—'} |"
        )
    lines += [f"| {bug} | 未运行 | — | — | — |" for bug in manifest["unavailable"]]
    lines += [
        "",
        "「草稿新增」：以该开关为目标的任务加入草稿后检出、而该任务自己的种子没有检出的重复次数；"
        "非目标任务的检出只写在说明列。"
        "只有开关影响的接口（`bugs.yaml` 的 `endpoints` 和 `observed_at`）上的失败才算检出，"
        "其他接口上的失败记为间接检出；开关全部跑完后再做一次无缺陷运行，"
        "届时不通过的用例记为「不可重复执行」，不参与检出。",
    ]
    return lines


def quality_section(counts):
    n = counts["non_prerequisite"]
    return [
        "## 草稿质量",
        "",
        "| 指标 | 结果 |",
        "|---|---:|",
        f"| 非前置草稿 | {n} |",
        f"| 误报（无缺陷环境下断言失败） | {ratio(counts['false_positives'], n)} |",
        f"| 跳过或出错（按根因） | {counts['skipped']} |",
        f"| 重复 | {ratio(counts['duplicates'], n)} |",
        f"| 不可重复执行 | {counts['unrepeatable']} |",
        f"| 破坏已有用例 | {counts['broken']} |",
    ]


def cost_section(manifest, counts):
    return [
        "## 成本",
        "",
        "| 指标 | 结果 |",
        "|---|---:|",
        f"| 模型请求 | {counts['requests']} |",
        f"| 输入 / 输出 Token | {counts['input_tokens']} / {counts['output_tokens']} |",
        f"| 生成耗时（秒，各样本合计） | {counts['seconds']:.1f} |",
        f"| 运行总耗时（秒） | {manifest['duration_seconds']:.1f} |",
    ]


def attribution_section(samples, labels):
    review = labels.get("review", {})
    confirmed, unconfirmed = Counter(), Counter()
    details = []
    for s in samples:
        for i in grouped(s):
            label = review.get(i["id"])
            if label and label.get("confirmed") is True:
                category = category_name(label["category"])
                confirmed[category] += 1
            else:
                category = category_name(i["category"])
                unconfirmed[category] += 1
            extra = f"（连带 {len(i['affected'])} 条）" if i.get("affected") else ""
            details.append(
                f"- [{i['id']}]({s['trace']}){extra} · {OWNERS[category]} · {category} · "
                f"{i['basis']} · {' → '.join(s['tools'] + ['输出'])}"
            )
    lines = ["## 归因", "", "| 责任方 | 类别 | 已确认 | 仅预分类 |", "|---|---|---:|---:|"]
    lines += [f"| {OWNERS[c]} | {c} | {confirmed[c]} | {unconfirmed[c]} |" for c in CATEGORIES]
    lines += ["", "### 条目（按根因，相关的排在一起）", "", *(details or ["无。"])]
    return lines


def sample_section(samples):
    lines = [
        "## 样本明细",
        "",
        "| 样本 | 状态 | 命中 | 误报 | 请求 | Token | 生成耗时（秒） |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for s in samples:
        tokens = sum(s["usage"].get(k, 0) for k in ("input_tokens", "output_tokens"))
        lines.append(
            f"| [{s['id']}]({s['trace']}) | {STATE_NAMES[s['sample_state']]} | "
            f"{len(s['hits'])}/{len(s['points'])} | {s['metrics'].get('false_positives', 0)} | "
            f"{s['usage'].get('requests', 0)} | {tokens} | {s['generation_seconds']:.2f} |"
        )
    return lines


def render_report(directory, labels_path=LABELS):
    manifest, samples, _ = read_current(directory)
    labels = read_labels(labels_path, manifest["id"])
    header = [
        f"# AI 助手评测 · {manifest['model']}",
        "",
        f"运行 `{manifest['id']}`，提交 `{manifest['git_sha']}`，"
        f"每个任务重复 {manifest['repeat']} 次。",
    ]
    if rescored := manifest.get("rescored"):
        header.append(
            f"由 `{rescored.get('from_id', manifest['id'])}` 在提交 `{rescored['git_sha']}` "
            "按当前任务和规则重评分，未重新生成。"
        )
    sections = [
        header,
        trust_section(trust(manifest, samples, labels)),
        coverage_section(coverage(samples), open_coverage(samples)),
        detection_section(manifest),
        quality_section(quality(samples)),
        cost_section(manifest, cost(samples)),
        attribution_section(samples, labels),
        sample_section(samples),
    ]
    text = "\n\n".join("\n".join(section) for section in sections)
    (directory / "report.md").write_text(text + "\n", encoding="utf-8")


def review(directory, labels_path=LABELS, ask=input, show=print):
    manifest, samples, _ = read_current(directory)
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


# Model names an audit by an assistant would be signed with; checked as whole words.
AGENT_NAMES = {"claude", "codex", "chatgpt", "gpt", "copilot", "gemini", "deepseek", "cursor"}


def auditor(by, kind):
    """The stored (name, kind) of an auditor, refusing blanks and assistants posing as people."""
    by = by.strip()
    if not by:
        raise ValueError("请用 --by 写明抽查人")
    if kind not in ("human", "agent"):
        raise ValueError("--kind 须为 human 或 agent")
    if kind == "human" and AGENT_NAMES & set(re.split(r"[^0-9a-z]+", by.lower())):
        raise ValueError(f"{by} 是 AI 助手的名字，请用 --kind agent")
    return by, kind


def audit(directory, n, seed, by, kind, labels_path=LABELS, ask=input, show=print):
    by, kind = auditor(by, kind)
    manifest, samples, _ = read_current(directory)
    run_id = manifest["id"]
    # An assistant's audit is kept apart, so a person can still audit the same rows.
    group = "audit" if kind == "human" else "agent_audit"
    existing = read_labels(labels_path, run_id).get(group, {})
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
        value = {"agree": answer == "y", "note": ask("备注 "), "by": by, "kind": kind}
        if answer == "n":
            value["category"] = "评测规则误判"
        save_label(labels_path, run_id, group, key, value)
    render_report(directory, labels_path)
