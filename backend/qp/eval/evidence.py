"""Gather the facts a reviewer needs to judge one attribution issue."""

import json

from pydantic import ValidationError

from qp.agent.drafts import same_input
from qp.engine.models import CaseSpec

REQUEST_EXTRAS = ("auth", "owner", "email_state", "resource_state", "order_status", "credential")
OUTCOME_TEXT = {
    "wrong": "预期错误",
    "insufficient": "断言不足",
    "unflagged": "未标待确认",
    "unknown": "未判定",
    "unexecuted": "未执行",
    "undrafted": "未起草",
}
DETAIL_TEXT = {"hedged": "只标了待确认", "weak": "缺少断言", "unreached": "请求没有达到该场景"}


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def parse_key(sample, issue):
    """Return (draft key, point id) named by an issue, following attribution.issues_for."""
    event = issue["event"]
    key = issue["id"].removeprefix(f"{sample['id']}/{event}/")
    if event == "miss":
        return None, key
    if sample.get("error") and event == sample.get("error_stage") and key == "generation":
        return None, None
    if event == "broken":
        return None, None
    if event in ("fail", "skip", "unrepeatable"):
        return key, None
    draft, _, point = key.rpartition("/")
    if not draft:
        return key, None
    return draft, None if point == "-" else point


def describe_request(pattern):
    parts = [pattern.method, pattern.path]
    parts += [
        f"{name}={getattr(pattern, name)}" for name in REQUEST_EXTRAS if getattr(pattern, name)
    ]
    if pattern.different_actor:
        parts.append("different_actor")
    parts += [
        f"{name}={compact(getattr(pattern, name))}"
        for name in ("body", "query")
        if getattr(pattern, name)
    ]
    text = " ".join(parts)
    return f"{text} after {describe_request(pattern.after)}" if pattern.after else text


def describe_point(task, point_id):
    point = next((p for p in task.points if p.id == point_id), None)
    if point:
        found = {"request": describe_request(point.request), "kind": point.kind}
        if point.expect:
            items = [f"status={point.expect.status}"]
            items += [f"{path}={compact(spec)}" for path, spec in point.expect.json_paths.items()]
            found["expect"] = ", ".join(items)
        return found
    covered = next((p for p in task.covered if p.id == point_id), None)
    if covered:
        found = {"request": describe_request(covered.request), "kind": "covered"}
        if covered.status is not None:
            found["status"] = covered.status
        return found
    return None


def describe_assertion(rule):
    if rule.get("type") == "status_eq":
        return f"status_eq {rule.get('expected')}"
    if rule.get("type") == "json_eq":
        return f"json_eq {rule.get('path')}={compact(rule.get('expected'))}"
    return f"{rule.get('type')} {rule.get('path')}"


def describe_case(case):
    request = f"{case.get('method', '?')} {case.get('path', '?')}"
    if case.get("query"):
        request += f" query={compact(case['query'])}"
    return {
        "title": case.get("title"),
        "request": request,
        "asserts": [describe_assertion(r) for r in case.get("assertions", [])],
    }


def describe_errors(evidence):
    errors = []
    if evidence.get("missing_vars"):
        errors.append("缺少变量 " + ", ".join(evidence["missing_vars"]))
    if evidence.get("error"):
        errors.append(evidence["error"])
    errors += evidence.get("failed_assertions") or []
    return errors


def describe_draft(sample, draft, recheck=False):
    found = {"key": draft["key"], **describe_case(draft.get("case", {}))}
    if draft.get("action") == "update":
        found["action"] = "update"
    if draft.get("is_prerequisite"):
        found["prerequisite"] = True
    if draft.get("coverage"):
        found["coverage"] = draft["coverage"]
    if draft.get("needs_confirmation"):
        found["confirm"] = draft.get("confirmation_note") or ""
    if status := sample.get("draft_status", {}).get(draft["key"]):
        found["status"] = status
    case_id = sample.get("case_ids", {}).get(draft["key"])
    errors = describe_errors(sample.get("clean_errors", {}).get(case_id, {}))
    if recheck:
        errors += describe_errors(sample.get("recheck_errors", {}).get(case_id, {}))
    if errors:
        found["errors"] = errors
    return found


def describe_candidate(sample, draft):
    """One line per same-endpoint draft, enough to tell whether a missed point was attempted."""
    case = draft.get("case", {})
    parts = [
        f"status {r.get('expected')}"
        for r in case.get("assertions", [])
        if r.get("type") == "status_eq"
    ]
    if draft.get("needs_confirmation"):
        parts.append("待确认")
    if (status := sample.get("draft_status", {}).get(draft["key"])) not in (None, "pass"):
        parts.append(status)
    line = f"{draft['key']}: {case.get('title')}"
    return f"{line} ({', '.join(parts)})" if parts else line


def tokens(sample, issue):
    draft, point = parse_key(sample, issue)
    return {t for t in (("draft", draft), ("point", point)) if t[1]}


def related_ids(sample, issue):
    own = tokens(sample, issue)
    return [
        other["id"]
        for other in sample["issues"]
        if other["id"] != issue["id"] and own & tokens(sample, other)
    ]


def grouped(sample):
    """Order a sample's issues so those sharing a draft or point sit next to each other."""
    remaining = list(sample["issues"])
    ordered = []
    while remaining:
        group = [remaining.pop(0)]
        seen = tokens(sample, group[0])
        for other in remaining[:]:
            if seen & tokens(sample, other):
                seen |= tokens(sample, other)
                group.append(other)
                remaining.remove(other)
        ordered += group
    return ordered


def same_input_seeds(case, seed):
    try:
        spec = CaseSpec.model_validate(case)
    except ValidationError:
        return []
    return [describe_case(c.model_dump(mode="json")) for c in seed if same_input(c, spec)]


def evidence_for(sample, issue, task, drafts, seed):
    """Summarise the task point, drafts, execution errors and seed cases behind an issue."""
    found = {}
    draft_key, point_id = parse_key(sample, issue)
    if point_id and (point := describe_point(task, point_id)):
        found["point"] = point
    by_key = {d["key"]: d for d in drafts}
    named = [by_key[draft_key]] if draft_key in by_key else []
    if issue.get("outcome"):
        found["outcome"] = OUTCOME_TEXT[issue["outcome"]] + (
            f"（{DETAIL_TEXT[issue['detail']]}）" if issue.get("detail") else ""
        )
        if results := [
            f"{m['draft']}: {m['result']}"
            for m in sample.get("matches", [])
            if m["point"] == point_id
        ]:
            found["results"] = results
    if issue["event"] == "miss":
        pattern = next((p.request for p in task.points if p.id == point_id), None)
        if candidates := [
            describe_candidate(sample, d)
            for d in drafts
            if pattern
            and not d.get("is_prerequisite")
            and d.get("case", {}).get("method") == pattern.method
            and d.get("case", {}).get("path") == pattern.path
        ]:
            found["candidates"] = candidates
    if named:
        recheck = issue["event"] == "unrepeatable"
        found["drafts"] = [describe_draft(sample, d, recheck) for d in named]
    elif issue["event"] == "unrepeatable":
        errors = describe_errors(sample.get("recheck_errors", {}).get(draft_key, {}))
        if errors:
            found["errors"] = errors
    if issue.get("affected"):
        found["affected"] = list(issue["affected"])
    if issue.get("owner"):
        found["owner"] = "模型" if issue["owner"] == "model" else "框架"
    if issue["event"] == "broken":
        key = issue["id"].removeprefix(f"{sample['id']}/broken/")
        if errors := describe_errors(sample.get("clean_errors", {}).get(key, {})):
            found["errors"] = errors
    # A covered point explains the duplicate itself; seed cases matter only without one.
    if issue["event"] == "duplicate" and named and point_id is None:
        if seeds := same_input_seeds(named[0].get("case", {}), seed):
            found["seed"] = seeds
    if related := related_ids(sample, issue):
        found["related"] = related
    return found
