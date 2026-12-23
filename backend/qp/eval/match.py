from qp.agent.drafts import same_input
from qp.eval.facts import Fact
from qp.eval.tasks import matches_value

# Expected values read from the facts: operator -> the fact holding the fields.
SOURCES = {"$request_body": "body", "$created_body": "created_body", "$stored": "stored"}


def request_matches(pattern, fact):
    if (pattern.method, pattern.path) != (fact.method, fact.path):
        return False
    if pattern.body and not matches_value(pattern.body, fact.body):
        return False
    if pattern.query and not matches_value(pattern.query, fact.query):
        return False
    unknown = False
    for name in ("auth", "owner", "email_state", "resource_state", "order_status", "credential"):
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
            prior = [request_matches(pattern.after, other) for other in candidates(pattern, fact)]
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


def candidates(pattern, fact):
    """Earlier requests that `after` may refer to, nearest first.

    They share the predecessor's path (and resource) and answered with `after.status`,
    or any 2xx by default: a rejected write did not change anything.
    """
    after = pattern.after
    for other in predecessors(pattern, fact):
        status = other.response_status
        if other.path != after.path or status is None:
            continue
        if status != after.status if after.status is not None else not 200 <= status < 300:
            continue
        yield other


def anchor(pattern, fact):
    """The nearest earlier request that matches `after`."""
    return next(
        (o for o in candidates(pattern, fact) if request_matches(pattern.after, o) is True), None
    )


def verdict(point, draft, fact=None):
    # Compare what was sent with what was asserted after the same rendering.
    rules = draft.case.assertions if fact is None or fact.assertions is None else fact.assertions
    statuses = {r.expected for r in rules if r.type == "status_eq"}
    if point.kind == "unspecified":
        if statuses or not all(point.allows(r) for r in rules):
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
        elif isinstance(value, dict) and (source := SOURCES.get(next(iter(value), None))):
            if fact is None:
                return "unknown"
            key = next(iter(value.values()))
            body = getattr(fact, source)
            if not isinstance(body, dict) or key not in body:
                return "unknown"
            value = body[key]
        elif isinstance(value, dict) and "$after_body" in value:
            if fact is None or point.request.after is None:
                return "unknown"
            previous = anchor(point.request, fact)
            if previous is None or not isinstance(previous.body, dict):
                return "weak"
            value = previous.body.get(value["$after_body"])
        if not any(
            r.type == "json_eq" and r.path == path and matches_value(value, r.expected)
            for r in rules
        ):
            return "weak"
    if fact is not None and fact.observed and fact.response_status != point.expect.status:
        # The assertion is right, but this request ended elsewhere without any fault, e.g.
        # another field was invalid too: the scenario itself was never exercised.
        return "unreached"
    return "hit"


def closed(covered, fact):
    """A covered request that lists body fields matches only bodies with no other fields."""
    allowed = covered.request.body
    if not allowed:
        return True
    return isinstance(fact.body, dict) and set(fact.body) <= {*allowed, *covered.optional}


def write_history(fact):
    family = fact.path.split("/")[1]
    return [
        (f.method, f.path, f.response_status)
        for f in fact.prior
        if f.method in {"POST", "PATCH", "DELETE"} and f.path.split("/")[1] == family
    ]


def assess(task, drafts, seed, facts, seed_facts=None, executed=None):
    """Match drafts with task points. `executed`, when given, names the drafts that ran:
    a draft that was skipped or errored covers nothing, whatever its literal request says."""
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
            if executed is not None and draft.key not in executed:
                result = "unexecuted"
            rows.append(
                {"draft": draft.key, "point": point.id, "result": result, "basis": point.basis}
            )
            if result == "hit":
                hits.add(point.id)
        statuses = {r.expected for r in draft.case.assertions if r.type == "status_eq"}
        target = next((c for c in seed if c.id == draft.target_case_id), None)
        # Prerequisites and updates that keep the target's input only add setup or assertions.
        exempt = draft.is_prerequisite or (
            draft.action == "update" and target is not None and same_input(target, draft.case)
        )
        covered = None
        if not matched_point and not exempt:
            covered = next(
                (
                    p
                    for p in task.covered
                    if (p.status is None or not statuses or statuses == {p.status})
                    and closed(p, fact)
                    and request_matches(p.request, fact) is True
                ),
                None,
            )
        duplicate = False
        for case in [] if exempt else seed:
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
