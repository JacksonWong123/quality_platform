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
                if name == "owner" and any(
                    earlier.method == "DELETE"
                    and earlier.path == fact.path
                    and earlier.resource == fact.resource
                    and earlier.response_status == 204
                    for earlier in fact.prior
                ):
                    return False
                unknown = True
            elif expected != actual:
                return False
    if pattern.after:
        if not fact.observed:
            unknown = True
        else:
            prior = [request_matches(pattern.after, other) for other in predecessors(pattern, fact)]
            if True not in prior:
                if None not in prior:
                    return False
                unknown = True
    return None if unknown else True


def predecessors(pattern, fact):
    for other in reversed(fact.prior):
        if other.path == fact.path and other.resource != fact.resource:
            continue
        if pattern.different_actor and (
            other.actor is None or fact.actor is None or other.actor == fact.actor
        ):
            continue
        yield other


def verdict(point, draft, fact=None):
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
        if isinstance(value, dict) and "$owned_total" in value:
            if fact is None or fact.owned_total is None:
                return "unknown"
            value = fact.owned_total
        elif isinstance(value, dict) and ("$request_body" in value or "$created_body" in value):
            if fact is None:
                return "unknown"
            op, key = next(iter(value.items()))
            body = fact.body if op == "$request_body" else fact.created_body
            if not isinstance(body, dict) or key not in body:
                return "unknown"
            value = body[key]
        elif isinstance(value, dict) and "$after_body" in value:
            if fact is None or point.request.after is None:
                return "unknown"
            previous = next(
                (
                    f
                    for f in predecessors(point.request, fact)
                    if request_matches(point.request.after, f) is True
                    and f.response_status is not None
                    and 200 <= f.response_status < 300
                ),
                None,
            )
            if previous is None or not isinstance(previous.body, dict):
                return "weak"
            value = previous.body.get(value["$after_body"])
        if not any(
            r.type == "json_eq" and r.path == path and matches_value(value, r.expected)
            for r in rules
        ):
            return "weak"
    return "hit"


def write_history(fact):
    family = fact.path.split("/")[1]
    return [
        (f.method, f.path, f.response_status)
        for f in fact.prior
        if f.method in {"POST", "PATCH", "DELETE"} and f.path.split("/")[1] == family
    ]


def assess(task, drafts, seed, facts, seed_facts=None):
    matches = []
    hits = set()
    for draft in drafts:
        fact = facts.get(str(draft.target_case_id or draft.key), Fact.literal(draft.case))
        rows = []
        matched_point = False
        for point in task.points:
            matched = request_matches(point.request, fact)
            if matched is False:
                continue
            matched_point |= matched is True
            result = verdict(point, draft, fact) if matched else "unknown"
            rows.append(
                {"draft": draft.key, "point": point.id, "result": result, "basis": point.basis}
            )
            if result == "hit":
                hits.add(point.id)
        statuses = {r.expected for r in draft.case.assertions if r.type == "status_eq"}
        covered = None
        if not matched_point:
            covered = next(
                (
                    p
                    for p in task.covered
                    if (p.status is None or not statuses or statuses == {p.status})
                    and request_matches(p.request, fact) is True
                ),
                None,
            )
        duplicate = False
        for case in seed:
            if case.id == draft.target_case_id or not same_input(case, draft.case):
                continue
            old = (facts if seed_facts is None else seed_facts).get(str(case.id))
            if old and (old.auth, old.owner, old.email_state) != (
                fact.auth,
                fact.owner,
                fact.email_state,
            ):
                continue
            if old and write_history(old) != write_history(fact):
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
