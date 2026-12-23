from qp.eval.metrics import draft_metrics, split_detections, unrepeatable

ENDPOINTS = {
    "post": "POST /orders",
    "patch": "PATCH /orders/{id}",
    "get": "GET /orders/{id}",
    "list": "GET /orders",
}


def test_paired_runs_ignore_skips_and_preexisting_failures():
    clean = {"post": "pass", "patch": "fail", "get": "pass"}
    mutant = {"post": "fail", "patch": "fail", "get": "skip"}
    assert split_detections(clean, clean, mutant, ENDPOINTS, {"POST /orders"}) == (["post"], [])
    # A failing prerequisite is not counted against non-prerequisite drafts.
    assert draft_metrics({"p": "patch"}, clean, set(), [])["false_positives"] == 0
    metrics = draft_metrics(
        {"a": "post", "b": "patch", "c": "get"},
        clean,
        {"a", "b"},
        [{"draft": "a", "result": "duplicate"}],
        ["get"],
    )
    assert metrics == {
        "drafts": 3,
        "non_prerequisite": 2,
        "executable": 3,
        "false_positives": 1,
        "duplicates": 1,
        "unrepeatable": 1,
    }


def test_failures_outside_the_fault_scope_are_indirect():
    clean = dict.fromkeys(ENDPOINTS, "pass")
    mutant = {"post": "fail", "patch": "fail", "get": "fail", "list": "error"}
    scope = {"PATCH /orders/{id}", "GET /orders/{id}"}  # affected + observed_at
    assert split_detections(clean, clean, mutant, ENDPOINTS, scope) == (["get", "patch"], ["post"])


def test_cases_failing_the_clean_recheck_detect_nothing():
    clean = dict.fromkeys(ENDPOINTS, "pass")
    recheck = {"post": "fail", "patch": "skip", "get": "pass", "list": "pass"}
    mutant = dict.fromkeys(ENDPOINTS, "fail")
    assert unrepeatable(clean, recheck) == ["patch", "post"]
    # A case that already failed the first clean run is a false positive, not unrepeatable.
    assert unrepeatable({"post": "fail"}, {"post": "fail"}) == []
    direct, indirect = split_detections(clean, recheck, mutant, ENDPOINTS, {"POST /orders"})
    assert (direct, indirect) == ([], ["get", "list"])


def test_matrix_off_target_and_added_hits():
    from qp.eval.metrics import matrix

    base = {"task": "t", "detections": {"other": []}}
    sample = {"repeat": 1, "task": "t", "targets": ["target"], "detections": {"other": ["id"]}}
    samples = [sample, dict(sample, repeat=2, detections={})]
    # A seed case of a third repeat detecting the bug does not make the task off-target.
    seed_only = dict(sample, task="s", repeat=3, case_ids={"d": "draft"})
    assert matrix(["other"], [seed_only], [base], "model", [])["other"]["off_target"] == []
    result = matrix(["other"], samples, [base], "model", [])
    assert result["other"] == {
        "seed": False,
        "hits": 1,
        "repeats": 2,
        "reference": 0,
        "reference_repeats": 1,
        # Detected only by a task not aimed at it: listed as off-target, never credited.
        "targeted": False,
        "added": False,
        "added_hits": 0,
        "off_target": ["t"],
        "indirect": 0,
    }
    aimed = [dict(s, targets=["other"]) for s in samples]
    row = matrix(["other"], aimed, [base], "model", [])["other"]
    assert (row["targeted"], row["added"], row["added_hits"], row["off_target"]) == (
        True,
        True,
        1,
        [],
    )


def test_coverage_quality_and_added_detection():
    from qp.eval.metrics import added_detection, coverage, quality

    def row(repeat, a, b):
        return {
            "task": "t",
            "repeat": repeat,
            "scenarios": {"a": "A", "b": "B"},
            "points": {"a": "documented", "b": "unspecified"},
            "outcomes": {"a": {"outcome": a}, "b": {"outcome": b}},
            "metrics": {"non_prerequisite": 2, "false_positives": 1},
            "broken": ["x"],
            "issues": [{"event": "skip"}, {"event": "fail"}, {"event": "error"}],
        }

    samples = [row(1, "hit", "unflagged"), row(2, "hit", "hit"), row(3, "wrong", "undrafted")]
    rows = coverage(samples)
    assert rows["documented"] == {
        "total": 3,
        "hit": 2,
        "wrong": 1,
        "points": 1,
        "stable": 0,
        "scenarios": 3,
        "scenario_hits": 2,
    }
    assert rows["unspecified"]["unflagged"] == 1 and rows["unspecified"]["undrafted"] == 1
    assert rows["implied"]["total"] == 0
    counts = quality(samples)
    assert (counts["non_prerequisite"], counts["false_positives"]) == (6, 3)
    assert (counts["skipped"], counts["broken"]) == (6, 3)
    manifest = {
        "matrix": {
            "a": {"seed": False, "hits": 2, "added_hits": 2, "repeats": 3},
            "b": {"seed": True, "hits": 3, "added_hits": 1, "repeats": 3},
            "c": {"seed": False, "hits": 1, "repeats": 3},
            "untargeted": {
                "seed": False,
                "hits": 0,
                "added_hits": 0,
                "repeats": 3,
                "targeted": False,
            },
            "stale": {"seed": False, "hits": 3, "repeats": 3},
        },
        "stale_bugs": ["stale"],
    }
    assert added_detection(manifest) == (3, 6)


def test_indirect_only_detections_are_counted_apart():
    from qp.eval.metrics import matrix

    baselines = [{"task": "t", "detections": {"bug": []}, "indirect": {"bug": ["seed"]}}]

    def sample(repeat, direct, indirect):
        return {
            "task": "t",
            "repeat": repeat,
            "targets": ["bug"],
            "detections": {"bug": direct},
            "indirect": {"bug": indirect},
        }

    samples = [sample(1, [], ["x"]), sample(2, ["y"], ["x"]), sample(3, [], [])]
    row = matrix(["bug"], samples, baselines, "model")["bug"]
    # Repeat 2 has a direct detection, so only repeat 1 counts as indirect-only.
    assert (row["seed"], row["hits"], row["indirect"], row["added_hits"]) == (False, 1, 1, 1)
    assert (row["added"], row["off_target"]) == (True, [])
    only_indirect = matrix(["bug"], [samples[0]], baselines, "model")["bug"]
    assert (only_indirect["hits"], only_indirect["added"], only_indirect["off_target"]) == (
        0,
        False,
        [],
    )


def test_added_detection_compares_each_task_with_its_own_seed():
    from qp.eval.metrics import matrix

    baselines = [
        {"task": "seeded", "detections": {"bug": ["seed-case"]}},
        {"task": "plain", "detections": {"bug": []}},
    ]

    def sample(task, repeat, found):
        return {"task": task, "repeat": repeat, "targets": ["bug"], "detections": {"bug": found}}

    # The seeded task only re-detects what its seed already caught: nothing is added.
    only_seeded = [sample("seeded", 1, ["seed-case"]), sample("plain", 1, [])]
    row = matrix(["bug"], only_seeded, baselines, "model")["bug"]
    assert (row["seed"], row["hits"], row["added"]) == (True, 1, False)

    # Drafts in the plain task catch it although another task's seed did too: still added.
    plain_drafts = [sample("seeded", 1, ["seed-case"]), sample("plain", 1, ["draft"])]
    row = matrix(["bug"], plain_drafts, baselines, "model")["bug"]
    assert (row["seed"], row["hits"], row["added"]) == (True, 1, True)


def test_placeholder_checks_say_whether_a_rendered_expectation_decided_a_hit():
    from types import SimpleNamespace

    from qp.agent.drafts import CaseDraft
    from qp.engine.models import AssertionResult
    from qp.eval.facts import Fact, rendered_assertions
    from qp.eval.metrics import placeholder_checks

    def drafted(key, expected="{{text:32}}", field="data.nickname", **request):
        assertions = [{"type": "status_eq", "expected": 200}]
        if expected is not None:
            assertions.append({"type": "json_eq", "path": field, "expected": expected})
        case = {"title": key, "method": "PATCH", "path": "/accounts/me", "assertions": assertions}
        case |= request or {"body": {"nickname": "{{text:32}}"}}
        return CaseDraft(key=key, action="create", basis="b", coverage="c", case=case)

    def rendered(draft):
        results = [
            AssertionResult(type=a.type, passed=True, expected="a" * 30 + "32", message="")
            for a in draft.case.assertions
        ]
        return Fact(
            "PATCH", "/accounts/me", {}, {}, assertions=rendered_assertions(draft.case, results)
        )

    def point(id, *paths):
        return SimpleNamespace(id=id, expect=SimpleNamespace(json_paths=dict.fromkeys(paths)))

    task = SimpleNamespace(
        points=[point("nickname-max", "data.nickname"), point("status-only"), point("other", "x")]
    )
    drafts = {
        "verified": drafted("verified"),
        # The placeholder sits in a path parameter, not the body.
        "in-path": drafted(
            "in-path",
            field="data.id",
            path="/accounts/{id}",
            path_params={"id": "{{text:12}}"},
            body=None,
        ),
        # A hit on a point that asks only for the status says nothing about the json_eq.
        "unused": drafted("unused"),
        "failed": drafted("failed"),
        # Records written before rendered assertions were kept.
        "stale": drafted("stale"),
        "skipped": drafted("skipped"),
        "literal": drafted("literal", expected="abc"),
        "plain": drafted("plain", expected=None, body={"nickname": "abc"}),
    }
    facts = {k: rendered(d) for k, d in drafts.items() if k not in ("stale", "skipped")}
    facts["stale"] = Fact("PATCH", "/accounts/me", {}, {})
    task.points.append(point("by-id", "data.id"))
    matches = [
        {"draft": "verified", "point": "nickname-max", "result": "hit"},
        {"draft": "verified", "point": "seen", "result": "duplicate"},
        {"draft": "in-path", "point": "by-id", "result": "hit"},
        {"draft": "unused", "point": "status-only", "result": "hit"},
        {"draft": "failed", "point": "nickname-max", "result": "weak"},
        {"draft": "stale", "point": "nickname-max", "result": "weak"},
        {"draft": "skipped", "point": "nickname-max", "result": "unexecuted"},
    ]
    executed = set(drafts) - {"skipped"}
    assert placeholder_checks(task, list(drafts.values()), facts, executed, matches) == [
        {"draft": "verified", "check": "verified"},
        {"draft": "in-path", "check": "verified"},
        {"draft": "unused", "check": "unused"},
        {"draft": "failed", "check": "failed"},
        {"draft": "stale", "check": "failed"},
        {"draft": "skipped", "check": "unexecuted"},
    ]


def test_a_scenario_shared_by_tasks_counts_once_per_repeat():
    from qp.eval.metrics import coverage, open_coverage

    def row(task, repeat, outcome, scenario="same"):
        return {
            "task": task,
            "repeat": repeat,
            "points": {"p": "documented"},
            "scenarios": {"p": scenario},
            "outcomes": {"p": {"outcome": outcome}},
        }

    samples = [
        row("special", 1, "hit"),
        row("order-open", 1, "undrafted"),
        row("special", 2, "wrong"),
        row("order-open", 2, "undrafted"),
        row("repair", 1, "undrafted", "other"),
        row("repair", 2, "hit", "other"),
    ]
    found = coverage(samples)["documented"]
    assert (found["hit"], found["total"]) == (2, 6)
    # Any task hitting the scenario in a repeat covers it for that repeat.
    assert (found["scenario_hits"], found["scenarios"]) == (2, 4)
    assert open_coverage(samples) == (0, 2)
    assert open_coverage(samples[:1]) == (0, 0)


def test_scenario_fingerprint_ignores_wording_but_not_the_action():
    from qp.eval.metrics import scenario
    from qp.eval.tasks import Point

    def point(**changes):
        fields = {
            "id": "p",
            "kind": "documented",
            "request": {"method": "POST", "path": "/orders", "body": {"quantity": 0}},
            "basis": "b",
            "expect": {"status": 422},
        }
        return Point(**fields | changes)

    assert scenario(point()) == scenario(point(id="q", basis="other words"))
    for change in (
        {"action": "update"},
        {"expect": {"status": 400}},
        {"kind": "implied"},
        {"request": {"method": "POST", "path": "/orders", "body": {"quantity": False}}},
        {"kind": "unspecified", "expect": None, "allow": ["json_not_exists"]},
    ):
        assert scenario(point()) != scenario(point(**change)), change


def test_repository_tasks_have_fewer_scenarios_than_points():
    from qp.eval.metrics import scenario
    from qp.eval.tasks import TASKS, load_tasks

    points = {(t.id, p.id): scenario(p) for t in load_tasks(TASKS) for p in t.points}
    assert points["account-duplicate", "case-variant"] == points["account-email", "case-variant"]
    # Repairing a seed case is another ability than writing the same input as a new case.
    assert points["order-qty-partial", "repair-q0"] != points["order-qty-boundary", "create-q0"]
