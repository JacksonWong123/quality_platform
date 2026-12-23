"""Attribution issues: one per root cause, preclassified into two-level categories."""

# Category -> who is responsible.
OWNERS = {
    "未想到隐含场景": "模型",
    "没用好上下文": "模型",
    "过度保守": "模型",
    "编造预期": "模型",
    "用例写错": "模型",
    "评测规则误判": "非模型",
    "框架或工具问题": "非模型",
}
CATEGORIES = tuple(OWNERS)
# Categories used before the two-level scheme, for labels confirmed under it.
LEGACY = {
    "文档未说明": "未想到隐含场景",
    "工具上下文不全": "框架或工具问题",
    "未遵循上下文": "没用好上下文",
    "模型编造预期": "编造预期",
    "草稿结构错误": "用例写错",
    "依赖准备错误": "用例写错",
    "评测规则误判": "评测规则误判",
}
# Outcome of a point in one sample, best first.
OUTCOMES = ("hit", "wrong", "insufficient", "unflagged", "unknown", "unexecuted", "undrafted")
OUTCOME_OF = {
    "hit": "hit",
    "wrong_expectation": "wrong",
    "guessed": "wrong",
    "weak": "insufficient",
    "hedged": "insufficient",
    "unreached": "insufficient",
    "unflagged": "unflagged",
    "unknown": "unknown",
    "unexecuted": "unexecuted",
}
MODEL_FAILURES = ("UnexpectedModelBehavior", "UsageLimitExceeded")


def category_name(name):
    return LEGACY.get(name, name) if name not in OWNERS else name


def tool_sequence(messages):
    calls = {}
    sequence = []
    for msg in messages:
        for part in msg.parts:
            if part.part_kind == "tool-call":
                name = part.tool_name
                if name == "get_endpoint_spec":
                    args = part.args_as_dict()
                    name += f"({args.get('method', '').upper()} {args.get('path', '')})"
                calls[part.tool_call_id] = name
            elif (
                part.part_kind == "tool-return"
                and part.outcome == "success"
                and part.tool_name != "final_result"
            ):
                sequence.append(calls.get(part.tool_call_id, part.tool_name))
    return sequence


def failure_owner(error, stage):
    """Whether a failed generation is the model's doing or the harness's."""
    if not error:
        return None
    if stage == "apply_error":
        return "model" if error.startswith("ValueError") else "framework"
    inner = error.removeprefix("GenerationFailure: ")
    return "model" if inner.startswith(MODEL_FAILURES) else "framework"


def point_outcomes(task, matches, hits, hedging):
    """Best outcome of every point across the drafts, with the reason for insufficient ones.

    `hedging` names the drafts that marked their behaviour as needing confirmation. Drafts
    that never ran already carry "unexecuted" from assess.
    """
    outcomes = {}
    for point in task.points:
        rows = [m for m in matches if m["point"] == point.id and m["result"] in OUTCOME_OF]
        found = {OUTCOME_OF[m["result"]] for m in rows} | ({"hit"} if point.id in hits else set())
        outcome = next((o for o in OUTCOMES if o in found), "undrafted")
        detail = None
        if outcome == "insufficient":
            weak = [m for m in rows if OUTCOME_OF[m["result"]] == "insufficient"]
            if any(m["result"] == "unreached" for m in weak):
                detail = "unreached"
            elif any(m["result"] == "hedged" or m["draft"] in hedging for m in weak):
                detail = "hedged"
            else:
                detail = "weak"
        outcomes[point.id] = {"outcome": outcome, "detail": detail}
    return outcomes


def skip_roots(extracts, draft_status, clean_errors, case_ids):
    """Map each skipped draft to the failed draft its missing variables depended on."""
    providers = {}
    for key, names in extracts.items():
        for name in names:
            providers.setdefault(name, []).append(key)

    def missing(key):
        return clean_errors.get(case_ids.get(key), {}).get("missing_vars") or []

    def upstream(key):
        if draft_status.get(key) != "skip":
            return None
        for name in missing(key):
            for provider in providers.get(name, []):
                if provider != key and draft_status.get(provider) not in (None, "pass"):
                    return provider
        return None

    roots = {}
    for key in draft_status:
        seen = {key}
        root = key
        while (parent := upstream(root)) and parent not in seen:
            seen.add(parent)
            root = parent
        if root != key:
            roots[key] = root
    return roots


def classify(event, sample, point=None, detail=None):
    tools = sample["tools"]
    if event == "generation":
        if failure_owner(sample["error"], sample["error_stage"]) == "framework":
            return "框架或工具问题"
        return "用例写错"
    if event in ("undrafted", "insufficient", "unflagged"):
        if event == "insufficient" and detail == "hedged":
            return "过度保守"
        if event == "insufficient" and detail == "unreached":
            return "用例写错"
        if event == "undrafted" and point.kind in ("implied", "unspecified"):
            return "未想到隐含场景"
        endpoint = f"get_endpoint_spec({point.request.method} {point.request.path})"
        if event == "undrafted" and endpoint not in tools:
            return "框架或工具问题"
        return "没用好上下文"
    if event == "unknown":
        return "评测规则误判"
    if event == "unexecuted":
        return "用例写错"
    if event == "duplicate":
        return "没用好上下文" if "list_cases" in tools else "框架或工具问题"
    if event in ("wrong", "guessed", "fail"):
        return "编造预期"
    return "用例写错"


def issues_for(sample, task):
    issues = []
    by_id = {p.id: p for p in task.points}

    def add(event, key, basis, category, **extra):
        issues.append(
            {
                "id": f"{sample['id']}/{event}/{key}",
                "event": event,
                "key": key,
                "basis": basis,
                "category": category,
                **extra,
            }
        )

    if sample["error"]:
        # The sample produced no drafts: one issue, not one per point.
        add(
            sample["error_stage"],
            "generation",
            sample["error"],
            classify("generation", sample),
            owner=failure_owner(sample["error"], sample["error_stage"]),
        )
        return issues
    outcomes = sample["outcomes"]
    for p in task.points:
        state = outcomes[p.id]
        if state["outcome"] != "hit":
            add(
                "miss",
                p.id,
                p.basis,
                classify(state["outcome"], sample, p, state["detail"]),
                outcome=state["outcome"],
                detail=state["detail"],
            )
    for m in sample["matches"]:
        point = by_id.get(m["point"])
        key = f"{m['draft']}/{m['point'] or '-'}"
        if m["result"] == "duplicate":
            add("duplicate", key, m["basis"], classify("duplicate", sample))
        elif m["result"] == "guessed" and outcomes[point.id]["outcome"] == "hit":
            # The point is covered elsewhere, but this draft still invented a status.
            add("guessed", key, m["basis"], classify("guessed", sample, point))
    roots = sample.get("skip_roots", {})
    affected = {}
    for key, root in roots.items():
        affected.setdefault(root, []).append(key)
    for key, status in sample["draft_status"].items():
        if status == "pass" or key in roots:
            continue
        evidence = sample["clean_errors"].get(sample["case_ids"].get(key), {})
        extra = {"affected": sorted(affected[key])} if key in affected else {}
        add(status, key, reason(evidence) or "", classify(status, sample), **extra)
    for key in sample["broken"]:
        add("broken", key, sample["clean_errors"][key]["title"], classify("broken", sample))
    drafts = {case_id: key for key, case_id in sample["case_ids"].items()}
    for case_id in sample.get("unrepeatable", []):
        evidence = sample["recheck_errors"].get(case_id, {})
        add(
            "unrepeatable",
            drafts.get(case_id, case_id),
            reason(evidence),
            classify("unrepeatable", sample),
        )
    return issues


def reason(evidence):
    if evidence.get("missing_vars"):
        return "缺少变量 " + ", ".join(evidence["missing_vars"])
    return evidence.get("error") or ", ".join(evidence.get("failed_assertions", []))
