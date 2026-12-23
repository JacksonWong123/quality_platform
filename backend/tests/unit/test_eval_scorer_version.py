"""Pin the scoring code so that changing it is a decision about the scorer version.

Results record SCORER_VERSION, and report, compare and labels refuse results scored by
another version. When this test fails, decide whether the change alters any score:
if it does, bump SCORER_VERSION in qp/eval/results.py and rescore the baselines; either
way, update PINNED to the new fingerprint.
"""

from qp.eval.results import SCORER_VERSION, scorer_fingerprint

PINNED = "f82927f60adc8df7139195b5f928f0cd27e42c8756f9b6cf84c307bd147ac386"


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


def test_fingerprint_covers_what_scoring_and_restoring_import():
    from qp.eval.results import scoring_files

    names = {p.as_posix().split("qp/", 1)[1] for p in scoring_files()}
    assert {"eval/match.py", "agent/drafts.py", "engine/http.py", "engine/render.py"} <= names
    assert {"eval/pipeline.py", "eval/rescore.py"} <= names
    # The archive model decides which rendered assertions a rescore gets back.
    assert "eval/executions.py" in names
    # Generation and live execution produce what is scored; they do not score it.
    assert not names & {"agent/generate.py", "agent/prompts.py", "engine/runner.py"}


def test_only_declared_live_modules_are_left_out_of_the_fingerprint():
    from qp.eval.results import NOT_SCORING, PACKAGE, qp_imports, scoring_files

    imported = {
        i.relative_to(PACKAGE).with_suffix("").as_posix()
        for path in scoring_files()
        for i in qp_imports(path)
    }
    # Every exclusion names a module scoring code imports, with the reason it is left out.
    assert set(NOT_SCORING) <= imported
    assert all(NOT_SCORING.values())


def committed(root, files, ignore=""):
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)
    (root / ".gitignore").write_text(ignore)
    git(root, "init", "-q")
    git(root, "add", ".")
    git(root, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
    return root


def test_dirty_worktree_leaves_out_the_commands_own_output(tmp_path):
    from qp.eval.results import dirty_worktree

    repo = committed(tmp_path / "repo", {"a.txt": "a\n"})
    (repo / "custom-out").mkdir()
    (repo / "custom-out/samples.jsonl").write_text("{}\n")
    assert dirty_worktree(repo) is True
    assert dirty_worktree(repo, exclude=[repo / "custom-out"]) is False
    # An output outside the repository is no part of it and breaks nothing.
    assert dirty_worktree(repo, exclude=[tmp_path / "elsewhere"]) is True
    (repo / "custom-out/samples.jsonl").unlink()
    assert dirty_worktree(repo, exclude=[tmp_path / "elsewhere"]) is False


def test_a_rescore_source_must_be_committed_as_it_is(tmp_path):
    from qp.eval.results import source_dirty

    repo = committed(
        tmp_path / "repo",
        {"evals/baselines/b/samples.jsonl": "{}\n", "evals/baselines/b/traces/t.json": "{}"},
        ignore="/evals/results/\n",
    )
    source = repo / "evals/baselines/b"
    assert source_dirty(source, repo) is False
    (source / "samples.jsonl").write_text('{"hits": []}\n')
    assert source_dirty(source, repo) is True
    git(repo, "checkout", "-q", ".")
    (source / "traces/extra.json").write_text("{}")
    assert source_dirty(source, repo) is True
    (source / "traces/extra.json").unlink()
    assert source_dirty(source, repo) is False
    # Results no commit holds cannot be reproduced from one.
    for elsewhere in (repo / "evals/results/r", repo / "evals/baselines/new", tmp_path / "out"):
        elsewhere.mkdir(parents=True)
        (elsewhere / "samples.jsonl").write_text("{}\n")
        assert source_dirty(elsewhere, repo) is True


def test_inputs_from_outside_the_repository_make_a_run_unreproducible(tmp_path):
    from qp.eval.cli import pinned
    from qp.eval.tasks import ROOT, load_tasks

    clean = {"git_sha": "a", "dirty": False}
    tasks = load_tasks(ROOT / "evals/tasks")
    (tmp_path / "t.yaml").write_bytes(tasks[0]._source_bytes)
    # --tasks outside the repository: its tasks are in no commit.
    assert pinned(clean, tmp_path, tasks[:1]) == {"git_sha": "a", "dirty": True}
    # So is a seed outside it, wherever the task file lives.
    tasks[0].seed = tmp_path / "seed.yaml"
    assert pinned(clean, ROOT / "evals/tasks", tasks[:1])["dirty"] is True
