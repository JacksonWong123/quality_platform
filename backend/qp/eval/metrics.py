import hashlib
import json
from collections import Counter, defaultdict

from qp.engine.render import GENERATED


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
        # Same population as non_prerequisite, the denominator it is reported against;
        # a failing prerequisite still shows up as its own attribution issue.
        "false_positives": sum(clean.get(case_ids[k]) == "fail" for k in ordinary if k in case_ids),
        "duplicates": len(duplicates & ordinary),
        "unrepeatable": len(set(case_ids.values()) & set(unstable)),
    }


KINDS = ("documented", "implied", "unspecified")
AUDIT_SIZE = 20
UNKNOWN_LIMIT = 3
USABLE, PENDING, UNUSABLE = "可用于对比", "待人工抽查", "不可用"


# Asks for a whole module without naming a field: what it covers was thought of unprompted.
OPEN_TASK = "order-open"


def scenario(point):
    """Fingerprint of what a point tests: tasks may ask for the same scenario under other ids."""
    text = json.dumps(point.model_dump(mode="json", exclude={"id", "basis"}), sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def coverage(samples):
    """Point outcomes per point kind, counted over point x repeat, plus points hit every time
    and scenarios x repeat, where any task hitting a scenario covers it for that repeat."""
    rows = {kind: Counter() for kind in KINDS}
    hits = defaultdict(list)
    scenarios = defaultdict(bool)
    for s in samples:
        for point, kind in s["points"].items():
            outcome = s["outcomes"][point]["outcome"]
            rows[kind]["total"] += 1
            rows[kind][outcome] += 1
            hits[kind, s["task"], point].append(outcome == "hit")
            scenarios[kind, s["repeat"], s["scenarios"][point]] |= outcome == "hit"
    for (kind, *_), values in hits.items():
        rows[kind]["points"] += 1
        rows[kind]["stable"] += all(values)
    for (kind, *_), covered in scenarios.items():
        rows[kind]["scenarios"] += 1
        rows[kind]["scenario_hits"] += covered
    return rows


def open_coverage(samples):
    """(hit, total) over point x repeat of the open task, whatever the kind."""
    outcomes = [
        o["outcome"] for s in samples if s["task"] == OPEN_TASK for o in s["outcomes"].values()
    ]
    return outcomes.count("hit"), len(outcomes)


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
    """(switch x repeat detected by drafts, switch x repeat) over targeted switches no seed
    detects. A switch no task aims at cannot be credited, so it stays out of the denominator;
    stale switches, and any in `exclude` (stale on the other side of a comparison), too.
    """
    skipped = {*manifest.get("stale_bugs", []), *exclude}
    rows = [
        row
        for bug, row in manifest["matrix"].items()
        if not row["seed"] and row.get("targeted", True) and bug not in skipped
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
    exempt = manifest["model"] == "reference"
    rows = sum(len(s["matches"]) for s in samples)
    result = {
        "samples": len(samples),
        "valid": states["valid"],
        "model_failures": states["model_failure"],
        "framework_failures": states["framework_failure"],
        "unknown": unknown,
        "reference_failures": list(manifest.get("reference_failures", [])),
        "stale_references": list(manifest.get("stale_references", [])),
        "audited": len(audits),
        "audit_exempt": exempt,
        "audit_required": 0 if exempt else AUDIT_SIZE,
        "agree": sum(a["agree"] for a in audits.values()),
        # Audits by assistants are shown but never count towards the human audit.
        "agent_audited": len(labels.get("agent_audit", {})),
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
    if not exempt and rows < AUDIT_SIZE:
        reasons.append(f"模型运行可抽查的匹配结果只有 {rows} 条，不足 {AUDIT_SIZE}")
    # Who audited is declared when the audit is recorded; names are not guessed at.
    if audits and not all(a.get("kind") == "human" and a.get("by") for a in audits.values()):
        reasons.append("抽查不是人工独立完成（抽查人：" + "、".join(auditors) + "）")
    rescored = manifest.get("rescored") or {}
    if manifest.get("dirty") or rescored.get("dirty"):
        reasons.append("运行或重评分时工作区有未提交改动，记录的提交无法复现")
    if rescored.get("source_dirty"):
        reasons.append("重评分读取的来源结果与提交中的不一致或未提交，记录的提交无法复现")
    pending = len(audits) < result["audit_required"]
    # Shown beside the checks; a model that never wrote such a draft is no fault of the run.
    result["placeholders"] = placeholder_summary(samples)
    result["reasons"] = reasons
    result["verdict"] = UNUSABLE if reasons else PENDING if pending else USABLE
    return result


def uses_generated(value):
    return bool(GENERATED.search(json.dumps(value, ensure_ascii=False, default=str)))


def placeholder_checks(task, drafts, facts, executed, matches):
    """Drafts whose request and json_eq expectation both use a generated string, and whether
    the engine's rendering of that expectation decided a hit:

    - verified: a hit on a point that requires the field the json_eq asserts;
    - failed: such a point matched without a hit, e.g. the rendering was not kept;
    - unused: executed, but no matched point requires that field;
    - unexecuted: the draft was skipped or errored.
    """
    required = {p.id: set(p.expect.json_paths) if p.expect else set() for p in task.points}
    rows = []
    for draft in drafts:
        case = draft.case
        paths = {
            a.path for a in case.assertions if a.type == "json_eq" and uses_generated(a.expected)
        }
        request = [case.path_params, case.query, case.headers, case.body]
        if not paths or not uses_generated(request):
            continue
        kept = (facts.get(draft.key) and facts[draft.key].assertions) or None
        rendered = kept is not None and not uses_generated(
            [getattr(a, "expected", None) for a in kept]
        )
        decisive = [
            m["result"]
            for m in matches
            if m["draft"] == draft.key and required.get(m["point"], set()) & paths
        ]
        if draft.key not in executed:
            check = "unexecuted"
        elif rendered and "hit" in decisive:
            check = "verified"
        else:
            check = "failed" if decisive else "unused"
        rows.append({"draft": draft.key, "check": check})
    return rows


def placeholder_summary(samples):
    found = defaultdict(list)
    for sample in samples:
        for row in sample.get("placeholder_checks", []):
            found[row["check"]].append(f"{sample['id']}/{row['draft']}")
    return dict(found)


def credited(sample, bug, seeded):
    return bool(
        sample["detections"].get(bug) and bug in sample["targets"] and sample["task"] not in seeded
    )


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
            # Credit drafts only in tasks aimed at the bug whose own seed missed it.
            "targeted": any(bug in s["targets"] for s in samples),
            "added": any(credited(s, bug, seeded) for s in samples),
            "added_hits": sum(
                any(credited(s, bug, seeded) for s in group) for group in groups.values()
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
