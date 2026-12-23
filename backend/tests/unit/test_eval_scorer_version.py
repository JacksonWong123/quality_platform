"""Pin the scoring code so that changing it is a decision about the scorer version.

Results record SCORER_VERSION, and report, compare and labels refuse results scored by
another version. When this test fails, decide whether the change alters any score:
if it does, bump SCORER_VERSION in qp/eval/results.py and rescore the baselines; either
way, update PINNED to the new fingerprint.
"""

from qp.eval.results import SCORER_VERSION, scorer_fingerprint

PINNED = "0cff915fd4bddbb561b566d60785660cb9e604c06615566ea2c88600566cc5cb"


def test_scoring_code_matches_the_pinned_fingerprint():
    assert scorer_fingerprint() == PINNED, (
        f"scoring code changed (SCORER_VERSION={SCORER_VERSION}): bump the version if scores "
        f"can change, then set PINNED = {scorer_fingerprint()!r}"
    )


def git(root, *args):
    import subprocess

    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


def test_dirty_worktree_covers_every_input_but_outputs(tmp_path):
    from qp.eval.results import dirty_worktree

    for path in (
        "cases/order.yaml",
        "evals/tasks/t.yaml",
        "evals/labels.yaml",
        "evals/baselines/b/r.md",
    ):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("x\n")
    (tmp_path / ".gitignore").write_text("/evals/results/\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "add", ".")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    assert dirty_worktree(tmp_path) is False
    # Outputs and ignored files do not make a run unreproducible.
    (tmp_path / "evals/labels.yaml").write_text("y\n")
    (tmp_path / "evals/baselines/b/r.md").unlink()
    (tmp_path / "evals/results").mkdir()
    (tmp_path / "evals/results/out.json").write_text("{}")
    assert dirty_worktree(tmp_path) is False
    # A seed outside evals/ and an untracked task both do.
    (tmp_path / "cases/order.yaml").write_text("changed\n")
    assert dirty_worktree(tmp_path) is True
    git(tmp_path, "checkout", "-q", "cases/order.yaml")
    (tmp_path / "evals/tasks/new.yaml").write_text("id: new\n")
    assert dirty_worktree(tmp_path) is True


def test_provenance_is_dirty_if_it_changed_during_the_run():
    from qp.eval.results import settled

    clean = {"git_sha": "a", "dirty": False}
    assert settled(clean, clean) == clean
    assert settled({"git_sha": "a", "dirty": True}, clean) == {"git_sha": "a", "dirty": True}
    # Committing the uncommitted inputs mid-run leaves a clean tree at a new commit.
    assert settled(clean, {"git_sha": "b", "dirty": False}) == {"git_sha": "a", "dirty": True}


def test_fingerprint_covers_what_scoring_imports():
    from qp.eval.results import scoring_files

    names = {p.as_posix().split("qp/", 1)[1] for p in scoring_files()}
    assert {"eval/match.py", "agent/drafts.py", "engine/http.py", "engine/render.py"} <= names
    assert {"eval/pipeline.py", "eval/rescore.py"} <= names
