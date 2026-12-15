from qp.eval.metrics import detected, draft_metrics


def test_paired_runs_ignore_skips_and_preexisting_failures():
    clean = {"a": "pass", "b": "fail", "c": "pass"}
    assert detected(clean, {"a": "fail", "b": "fail", "c": "skip"}) == ["a"]
    metrics = draft_metrics(
        {"a": "a", "b": "b", "c": "c"}, clean, {"a", "b"}, [{"draft": "a", "result": "duplicate"}]
    )
    assert metrics == {
        "drafts": 3,
        "non_prerequisite": 2,
        "executable": 3,
        "false_positives": 1,
        "duplicates": 1,
    }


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
    }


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
