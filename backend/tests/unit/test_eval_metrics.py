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
