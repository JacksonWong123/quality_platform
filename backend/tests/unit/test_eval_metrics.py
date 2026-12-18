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


def test_matrix_stability_and_off_target():
    from qp.eval.metrics import aggregate, matrix

    base = {"task": "t", "detections": {"other": []}}
    sample = {
        "repeat": 1,
        "task": "t",
        "targets": ["target"],
        "detections": {"other": ["id"]},
        "metrics": {"drafts": 2},
        "broken": ["broken"],
        "usage": {"requests": 1, "input_tokens": 3},
        "points": {"a": "documented", "b": "unspecified"},
        "hits": ["a", "b"],
        "matches": [{"point": "b", "result": "hit"}],
    }
    samples = [sample, dict(sample, repeat=2, hits=["a"], detections={})]
    counts = aggregate(samples)
    assert (counts["stable"], counts["points"], counts["unspecified_hit"], counts["broken"]) == (
        1,
        2,
        1,
        2,
    )
    result = matrix(["other"], samples, [base], "model", [])
    assert result["other"] == {
        "seed": False,
        "hits": 1,
        "repeats": 2,
        "reference": 0,
        "reference_repeats": 1,
        "added": True,
        "off_target": ["t"],
        "indirect": 0,
    }


def test_indirect_only_detections_are_counted_apart():
    from qp.eval.metrics import matrix

    baselines = [{"task": "t", "detections": {"bug": []}, "indirect": {"bug": ["seed"]}}]

    def sample(repeat, direct, indirect):
        return {
            "task": "t",
            "repeat": repeat,
            "targets": [],
            "detections": {"bug": direct},
            "indirect": {"bug": indirect},
        }

    samples = [sample(1, [], ["x"]), sample(2, ["y"], ["x"]), sample(3, [], [])]
    row = matrix(["bug"], samples, baselines, "model")["bug"]
    # Repeat 2 has a direct detection, so only repeat 1 counts as indirect-only.
    assert (row["seed"], row["hits"], row["indirect"]) == (False, 1, 1)
    assert (row["added"], row["off_target"]) == (True, ["t"])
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
