CATEGORIES = (
    "文档未说明",
    "工具上下文不全",
    "未遵循上下文",
    "模型编造预期",
    "草稿结构错误",
    "依赖准备错误",
    "评测规则误判",
)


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


def classify(event, kind, tools, endpoint):
    if event == "miss":
        if kind in ("implied", "unspecified"):
            return "文档未说明"
        return "未遵循上下文" if f"get_endpoint_spec({endpoint})" in tools else "工具上下文不全"
    if event == "duplicate":
        return "未遵循上下文" if "list_cases" in tools else "工具上下文不全"
    if event == "hedged":
        return "未遵循上下文"
    if event in ("wrong_expectation", "guessed", "fail"):
        return "模型编造预期"
    if event in ("skip", "broken", "unrepeatable"):
        return "依赖准备错误"
    if event in ("unknown", "weak", "unflagged"):
        return "未遵循上下文"
    return "草稿结构错误"


def issues_for(sample, task):
    issues = []
    by_id = {p.id: p for p in task.points}

    def add(event, key, point=None, basis=""):
        endpoint = f"{point.request.method} {point.request.path}" if point else ""
        issues.append(
            {
                "id": f"{sample['id']}/{event}/{key}",
                "event": event,
                "key": key,
                "basis": basis or (point.basis if point else ""),
                "category": classify(
                    event, point.kind if point else None, sample["tools"], endpoint
                ),
            }
        )

    if sample["error"]:
        add(sample["error_stage"], "generation", basis=sample["error"])
    for p in task.points:
        if p.id not in sample["hits"]:
            add("miss", p.id, p)
    for m in sample["matches"]:
        if m["result"] not in ("hit", "extra"):
            add(m["result"], f"{m['draft']}/{m['point'] or '-'}", by_id.get(m["point"]), m["basis"])
    for key, status in sample["draft_status"].items():
        if status != "pass":
            evidence = sample["clean_errors"].get(sample["case_ids"].get(key), {})
            add(status, key, basis=reason(evidence) or sample["error"] or "")
    for key in sample["broken"]:
        add("broken", key, basis=sample["clean_errors"][key]["title"])
    drafts = {case_id: key for key, case_id in sample["case_ids"].items()}
    for case_id in sample.get("unrepeatable", []):
        evidence = sample["recheck_errors"].get(case_id, {})
        add("unrepeatable", drafts.get(case_id, case_id), basis=reason(evidence))
    return issues


def reason(evidence):
    if evidence.get("missing_vars"):
        return "缺少变量 " + ", ".join(evidence["missing_vars"])
    return evidence.get("error") or ", ".join(evidence.get("failed_assertions", []))
