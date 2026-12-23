from qp.eval.catalog import load_catalog
from qp.eval.tasks import ROOT, TASKS, check_tasks, load_tasks


def test_all_reference_tasks():
    tasks = load_tasks(TASKS)
    assert len(tasks) == 20
    catalog = load_catalog()
    assert len(catalog) == 35
    check_tasks(tasks, catalog)


def test_equivalent_and_non_triggering_inputs():
    from qp.eval.tasks import matches_value

    tasks = {t.id: {p.id: p.request.body for p in t.points} for t in load_tasks(TASKS)}
    qty = tasks["order-qty-invalid"]
    assert matches_value(qty["negative"], {"quantity": -1})
    for value in ("1", "99", "005"):
        assert matches_value(qty["string"], {"quantity": value})
    for value in ("0", "100", "abc"):
        assert not matches_value(qty["string"], {"quantity": value})
    status = tasks["order-status"]
    assert matches_value(status["status-deleted"], {"status": "shipped"})
    for value in ("created", "CANCELLED", " "):
        assert not matches_value(status["status-deleted"], {"status": value})
    for value in (1, 2, 3, 0, -1, 2**64):
        assert matches_value(status["status-2"], {"status": value})
    for value in (True, False, "2", 2.0):
        assert not matches_value(status["status-2"], {"status": value})
    assert not matches_value(tasks["account-email"]["no-at"], {"email": " "})


def test_cross_account_points_allow_error_body():
    from qp.agent.drafts import CaseDraft
    from qp.eval.match import verdict

    points = {p.id: p for t in load_tasks(TASKS) if t.id == "order-others" for p in t.points}

    def draft(key, method, assertions):
        return CaseDraft(
            key=key,
            action="create",
            basis="schema",
            coverage="cross account",
            needs_confirmation=True,
            confirmation_note="confirm",
            case={
                "title": key,
                "method": method,
                "path": "/orders/{id}",
                "path_params": {"id": "1"},
                "assertions": assertions,
            },
        )

    for key, method in (("other-get", "GET"), ("other-patch", "PATCH"), ("other-delete", "DELETE")):
        safe = [
            {"type": "json_not_exists", "path": "data.id"},
            {"type": "json_exists", "path": "error.code"},
        ]
        leak = [{"type": "json_exists", "path": "data.id"}]
        assert verdict(points[key], draft(key, method, safe)) == "hit"
        assert verdict(points[key], draft(key, method, leak)) == "guessed"


def test_reference_corpus_exercises_rendered_assertions():
    """CI's live reference run is what proves a {{text:N}} json_eq scores as a hit."""
    from qp.engine.render import GENERATED
    from qp.eval.tasks import TASKS, load_tasks

    rendered = [
        (task.id, draft.key)
        for task in load_tasks(TASKS)
        for draft in task.reference_set(task.seed_cases()).drafts
        for rule in draft.case.assertions
        if rule.type == "json_eq"
        and isinstance(rule.expected, str)
        and GENERATED.search(rule.expected)
    ]
    assert ("account-nickname", "nickname-max") in rendered


def test_revised_point_definitions():
    from qp.eval.facts import Fact
    from qp.eval.match import request_matches
    from qp.eval.tasks import matches_value

    tasks = {t.id: {p.id: p for p in t.points} for t in load_tasks(TASKS)}
    body = tasks["order-qty-invalid"]["integral-float"].request.body
    for value in (1.0, 2.0, 99.0):
        assert matches_value(body, {"quantity": value})
    for value in (0.0, 100.0, 1.5, 5):
        assert not matches_value(body, {"quantity": value})
    # The contract says nothing about letter case, so neither task may demand a status.
    for name in ("account-duplicate", "account-email"):
        assert tasks[name]["case-variant"].kind == "unspecified"

    def patch(body, owner, state="exists"):
        return Fact(
            "PATCH", "/orders/{id}", body, {}, auth="valid", owner=owner, resource_state=state
        )

    q99 = tasks["order-patch-qty"]["patch-q99"].request
    assert request_matches(q99, patch({"quantity": 99}, "self")) is True
    assert request_matches(q99, patch({"quantity": 99}, "other")) is False
    assert request_matches(q99, patch({"quantity": 99}, "nobody", "deleted")) is False
    created = patch({"status": "created"}, "other")
    created.order_status = "created"
    assert request_matches(tasks["order-status"]["status-created"].request, created) is False


def test_open_task_samples_every_dimension():
    from qp.eval.metrics import scenario

    tasks = {t.id: t for t in load_tasks(TASKS)}
    opened = tasks.pop("order-open")
    special = {scenario(p) for t in tasks.values() for p in t.points}
    assert len(opened.points) == 13
    # Every point is drawn from a specialised task, so both report the same scenario.
    assert {scenario(p) for p in opened.points} <= special
    fields = [p for p in opened.points if p.request.body and p.request.auth == "valid"]
    # Five field inputs plus the status value; the rest is access, lifecycle and isolation.
    assert len(fields) == 6
    # Switches the seed already detects would credit nothing to the drafts.
    assert not {"list_leak", "patch_not_saved", "cancelled_undeletable"} & set(opened.bugs)


def test_holdout_tasks_are_kept_apart():
    holdout = load_tasks(ROOT / "evals/holdout")
    catalog = load_catalog()
    check_tasks(holdout, catalog)
    assert len(holdout) == 5
    kinds = [p.kind for t in holdout for p in t.points]
    assert [kinds.count(k) for k in ("implied", "documented", "unspecified")] == [5, 3, 1]
    # Each aims at one switch of its own, so the main tasks give nothing away about them.
    switches = [bug for t in holdout for bug in t.bugs]
    assert len(switches) == len(set(switches)) == 5
    assert not set(switches) & {bug for t in load_tasks(TASKS) for bug in t.bugs}
