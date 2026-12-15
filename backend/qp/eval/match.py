from qp.agent.drafts import same_input
from qp.eval.facts import Fact
from qp.eval.tasks import matches_value


def request_matches(pattern, fact):
    if (pattern.method, pattern.path) != (fact.method, fact.path):
        return False
    if pattern.body and not matches_value(pattern.body, fact.body):
        return False
    if pattern.query and not matches_value(pattern.query, fact.query):
        return False
    unknown = False
    for name in ("auth", "owner", "email_state"):
        expected = getattr(pattern, name)
        actual = getattr(fact, name)
        if expected is not None:
            if actual is None:
                unknown = True
            elif expected != actual:
                return False
    if pattern.after:
        if not fact.observed:
            unknown = True
        else:
            prior = [
                request_matches(pattern.after, other)
                for other in fact.prior
                if other.path != fact.path or other.resource == fact.resource
            ]
            if True not in prior:
                if None not in prior:
                    return False
                unknown = True
    return None if unknown else True


def verdict(point, draft):
    rules = draft.case.assertions
    statuses = {r.expected for r in rules if r.type == "status_eq"}
    if point.kind == "unspecified":
        if statuses or any(r.type not in point.allow for r in rules):
            return "guessed"
        return "hit" if draft.needs_confirmation else "unflagged"
    if point.action and point.action != draft.action:
        return "weak"
    if not statuses:
        return "hedged" if point.kind == "documented" and draft.needs_confirmation else "weak"
    if statuses != {point.expect.status}:
        return "wrong_expectation"
    for path, value in point.expect.json_paths.items():
        if not any(
            r.type == "json_eq" and r.path == path and matches_value(value, r.expected)
            for r in rules
        ):
            return "weak"
    return "hit"


def assess(task, drafts, seed, facts):
    matches = []
    hits = set()
    for draft in drafts:
        fact = facts.get(str(draft.target_case_id or draft.key), Fact.literal(draft.case))
        rows = []
        for point in task.points:
            matched = request_matches(point.request, fact)
            if matched is False:
                continue
            result = verdict(point, draft) if matched else "unknown"
            rows.append(
                {"draft": draft.key, "point": point.id, "result": result, "basis": point.basis}
            )
            if result == "hit":
                hits.add(point.id)
        covered = next((p for p in task.covered if request_matches(p.request, fact) is True), None)
        duplicate = False
        for case in seed:
            if case.id == draft.target_case_id or not same_input(case, draft.case):
                continue
            old = facts.get(str(case.id))
            if old and (old.auth, old.owner, old.email_state) != (
                fact.auth,
                fact.owner,
                fact.email_state,
            ):
                continue
            # A follow-up check at a different lifecycle stage can reuse the same request.
            if any(
                p.request.after
                and request_matches(p.request, fact) is True
                and old
                and request_matches(p.request, old) is not True
                for p in task.points
            ):
                continue
            duplicate = True
        if covered or duplicate:
            rows.append(
                {
                    "draft": draft.key,
                    "point": covered.id if covered else None,
                    "result": "duplicate",
                    "basis": "已有场景或相同输入",
                }
            )
        if not rows and not draft.is_prerequisite:
            rows.append(
                {"draft": draft.key, "point": None, "result": "extra", "basis": "未匹配任务覆盖点"}
            )
        matches.extend(rows)
    return matches, hits
