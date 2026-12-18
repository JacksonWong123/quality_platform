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


def aggregate(samples):
    counts = Counter()
    stable = defaultdict(list)
    for s in samples:
        counts.update(s["metrics"])
        counts["broken"] += len(s["broken"])
        counts["requests"] += s["usage"].get("requests", 0)
        counts["tokens"] += sum(s["usage"].get(k, 0) for k in ("input_tokens", "output_tokens"))
        for point, kind in s["points"].items():
            counts[kind] += 1
            hit = point in s["hits"]
            counts[kind + "_hit"] += hit
            stable[s["task"], point].append(hit)
            if kind == "unspecified" and any(
                m["point"] == point and m["result"] != "unknown" for m in s["matches"]
            ):
                counts["unspecified_seen"] += 1
    counts["stable"] = sum(all(v) for v in stable.values())
    counts["points"] = len(stable)
    return counts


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
            "off_target": sorted(
                {s["task"] for s in samples if s["detections"].get(bug) and bug not in s["targets"]}
            ),
            # Repeats where the fault only broke cases outside its endpoints.
            "indirect": sum(
                not any(s["detections"].get(bug) for s in group)
                and any(s.get("indirect", {}).get(bug) for s in group)
                for group in groups.values()
            ),
        }
    return rows
