from collections import Counter, defaultdict


def unrepeatable(clean, recheck):
    """Cases that passed the first clean run but not the clean run after all faults."""
    return sorted(k for k, status in clean.items() if status == "pass" and recheck.get(k) != "pass")


def split_detections(clean, recheck, mutant, endpoints, scope):
    """Split the cases a fault made fail into direct (inside its scope) and indirect."""
    direct, indirect = [], []
    for key, status in sorted(clean.items()):
        if status == "pass" and recheck.get(key) == "pass" and mutant.get(key) == "fail":
            (direct if endpoints.get(key) in scope else indirect).append(key)
    return direct, indirect


def draft_metrics(case_ids, clean, ordinary, matches, unstable=()):
    statuses = Counter(clean.get(case_id) for case_id in case_ids.values())
    duplicates = {row["draft"] for row in matches if row["result"] == "duplicate"}
    return {
        "drafts": len(case_ids),
        "non_prerequisite": len(ordinary),
        "executable": statuses["pass"] + statuses["fail"],
        "false_positives": statuses["fail"],
        "duplicates": len(duplicates & ordinary),
        "unrepeatable": len(set(case_ids.values()) & set(unstable)),
    }


KINDS = ("documented", "implied", "unspecified")
AUDIT_SIZE = 20
UNKNOWN_LIMIT = 3
USABLE, PENDING, UNUSABLE = "可用于对比", "待人工抽查", "不可用"


def coverage(samples):
    """Point outcomes per point kind, counted over point x repeat, plus points hit every time."""
    rows = {kind: Counter() for kind in KINDS}
    hits = defaultdict(list)
    for s in samples:
        for point, kind in s["points"].items():
            outcome = s["outcomes"][point]["outcome"]
            rows[kind]["total"] += 1
            rows[kind][outcome] += 1
            hits[kind, s["task"], point].append(outcome == "hit")
    for (kind, *_), values in hits.items():
        rows[kind]["points"] += 1
        rows[kind]["stable"] += all(values)
    return rows


def quality(samples):
    """Draft-level problems, with skips and errors counted once per root cause."""
    counts = Counter()
    for s in samples:
        for key in ("non_prerequisite", "false_positives", "duplicates", "unrepeatable"):
            counts[key] += s["metrics"].get(key, 0)
        counts["broken"] += len(s["broken"])
        counts["skipped"] += sum(i["event"] in ("skip", "error") for i in s["issues"])
    return counts


def cost(samples):
    counts = Counter()
    for s in samples:
        for key in ("requests", "input_tokens", "output_tokens"):
            counts[key] += s["usage"].get(key, 0)
        counts["seconds"] += s.get("generation_seconds", 0)
    return counts


def added_detection(manifest, exclude=()):
    """(switch x repeat detected by drafts, switch x repeat) over switches no seed detects.

    Stale switches, and any in `exclude` (stale on the other side of a comparison), are left out.
    """
    skipped = {*manifest.get("stale_bugs", []), *exclude}
    rows = [
        row for bug, row in manifest["matrix"].items() if not row["seed"] and bug not in skipped
    ]
    return sum(row.get("added_hits", row["hits"]) for row in rows), sum(
        row["repeats"] for row in rows
    )


def trust(manifest, samples, labels):
    """Whether a run can be compared with others, and what stands in the way."""
    from qp.eval.attribution import OWNERS, category_name

    states = Counter(s.get("sample_state", "valid") for s in samples)
    unknown = sum(o["outcome"] == "unknown" for s in samples for o in s["outcomes"].values())
    review = labels.get("review", {})
    confirmed = [
        review[i["id"]]
        for s in samples
        for i in s["issues"]
        if review.get(i["id"], {}).get("confirmed") is True
    ]
    audits = labels.get("audit", {})
    auditors = sorted({str(a.get("by") or "未记录") for a in audits.values()})
    required = min(AUDIT_SIZE, sum(len(s["matches"]) for s in samples))
    result = {
        "samples": len(samples),
        "valid": states["valid"],
        "model_failures": states["model_failure"],
        "framework_failures": states["framework_failure"],
        "unknown": unknown,
        "reference_failures": list(manifest.get("reference_failures", [])),
        "stale_references": list(manifest.get("stale_references", [])),
        "audited": len(audits),
        "audit_required": 0 if manifest["model"] == "reference" else required,
        "agree": sum(a["agree"] for a in audits.values()),
        "auditors": auditors,
        "non_model": sum(OWNERS[category_name(c["category"])] == "非模型" for c in confirmed),
    }
    reasons = []
    if result["framework_failures"]:
        reasons.append(f"框架原因的生成失败 {result['framework_failures']} 个")
    if unknown > UNKNOWN_LIMIT:
        reasons.append(f"未判定的点 {unknown} 个，超过 {UNKNOWN_LIMIT}")
    if result["reference_failures"]:
        reasons.append(f"参考答案自检未通过 {len(result['reference_failures'])} 项")
    if audits and any(a == "未记录" or a.lower().startswith("claude") for a in auditors):
        reasons.append("抽查不是人工独立完成（抽查人：" + "、".join(auditors) + "）")
    pending = len(audits) < result["audit_required"]
    result["reasons"] = reasons
    result["verdict"] = UNUSABLE if reasons else PENDING if pending else USABLE
    return result


def drafted(sample, bug):
    found = sample["detections"].get(bug) or []
    if "case_ids" not in sample:
        return bool(found)
    return bool(set(found) & set(sample["case_ids"].values()))


def matrix(bugs, samples, baselines, model, references=()):
    rows = {}
    groups = defaultdict(list)
    for sample in samples:
        groups[sample["repeat"]].append(sample)
    for bug in bugs:
        seeded = {s["task"] for s in baselines if s["detections"].get(bug)}
        count = sum(any(s["detections"].get(bug) for s in group) for group in groups.values())
        rows[bug] = {
            "seed": bool(seeded),
            "hits": count,
            "repeats": len(groups),
            "reference": count
            if model == "reference"
            else int(any(s["detections"].get(bug) for s in references)),
            "reference_repeats": len(groups) if model == "reference" else 1,
            # Credit drafts only where their own task's seed missed the bug.
            "added": any(s["detections"].get(bug) and s["task"] not in seeded for s in samples),
            "added_hits": sum(
                any(s["detections"].get(bug) and s["task"] not in seeded for s in group)
                for group in groups.values()
            ),
            # Tasks not aimed at the bug whose drafts (not seeds) detected it anyway.
            "off_target": sorted(
                {s["task"] for s in samples if drafted(s, bug) and bug not in s["targets"]}
            ),
            # Repeats where the fault only broke cases outside its endpoints.
            "indirect": sum(
                not any(s["detections"].get(bug) for s in group)
                and any(s.get("indirect", {}).get(bug) for s in group)
                for group in groups.values()
            ),
        }
    return rows
