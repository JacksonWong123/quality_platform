import ast
import hashlib
import json
import os
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

from qp.io.cases_yaml import yaml_format


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_lines(path, rows):
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_run(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text())

    def lines(name):
        return [json.loads(line) for line in (directory / name).read_text().splitlines() if line]

    return manifest, lines("samples.jsonl"), lines("baseline.jsonl")


SCHEMA_VERSION = 2
# Bump when a change to the scoring code can change any score; tests pin the code's
# fingerprint so that every change to it forces that decision.
SCORER_VERSION = 2
PACKAGE = Path(__file__).resolve().parents[1]
REPO = PACKAGE.parents[1]
# Modules that decide scores; everything in qp they import counts as scoring code too.
SCORING_ROOTS = (
    "eval/attribution",
    "eval/catalog",
    "eval/facts",
    "eval/match",
    "eval/metrics",
    "eval/tasks",
)
# Orchestration that also shapes result rows, fingerprinted without following its imports.
SCORING_SHELLS = ("eval/pipeline", "eval/rescore")
# Written by runs and reviews, never read when scoring.
OUTPUTS = ("evals/baselines", "evals/labels.yaml", "docs")


def module_file(name):
    path = PACKAGE.joinpath(*name.split(".")[1:])
    for candidate in (path.with_suffix(".py"), path / "__init__.py"):
        if candidate.is_file():
            return candidate
    return None


def qp_imports(path):
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name for a in node.names if a.name.startswith("qp.")}
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("qp"):
            found.add(node.module)
            found |= {f"{node.module}.{a.name}" for a in node.names}
    return {f for name in found if (f := module_file(name))}


def scoring_files():
    pending = [PACKAGE / f"{name}.py" for name in SCORING_ROOTS]
    seen = set()
    while pending:
        path = pending.pop()
        if path not in seen:
            seen.add(path)
            pending.extend(qp_imports(path))
    return sorted(seen | {PACKAGE / f"{name}.py" for name in SCORING_SHELLS})


def scorer_fingerprint():
    digest = hashlib.sha256()
    for path in scoring_files():
        digest.update(path.relative_to(PACKAGE).as_posix().encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def dirty_worktree(root=REPO):
    """Whether anything a run could read differs from HEAD, untracked files included, so the
    recorded commit cannot reproduce it. Outputs and ignored files do not count."""
    excluded = [f":(exclude){path}" for path in OUTPUTS]
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all", "--", ".", *excluded],
        cwd=root,
        capture_output=True,
        text=True,
    )
    return status.returncode != 0 or bool(status.stdout.strip())


def provenance(root=REPO):
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True
    ).stdout.strip()
    return {"git_sha": sha, "dirty": dirty_worktree(root)}


def settled(start, end):
    """Provenance taken when inputs were loaded, made dirty if it changed before the end."""
    return {"git_sha": start["git_sha"], "dirty": start["dirty"] or end != start}


def read_current(directory):
    """read_run for results in the current schema scored by the current scorer.

    Older results must be rescored first, so one report or comparison never mixes scorers.
    """
    manifest, samples, baselines = read_run(directory)
    if samples and any(s.get("schema_version") != SCHEMA_VERSION for s in samples):
        raise ValueError(
            f"{directory} 是旧版结果格式，请先用 qp eval rescore 按当前任务和规则重评分"
        )
    if manifest.get("scorer_version") != SCORER_VERSION:
        raise ValueError(
            f"{directory} 的评分版本为 {manifest.get('scorer_version', '未记录')}，"
            f"当前为 {SCORER_VERSION}，请先用 qp eval rescore 按当前规则重评分"
        )
    return manifest, samples, baselines


def read_labels(path, run_id):
    labels = yaml_format().load(path.read_text()) if path.exists() else {}
    return (labels or {}).get(run_id, {})


def save_label(path, run_id, group, key, value):
    save_labels(path, run_id, group, {key: value})


def save_labels(path, run_id, group, values):
    yaml = yaml_format()
    all_labels = (yaml.load(path.read_text()) or {}) if path.exists() else {}
    all_labels.setdefault(run_id, {}).setdefault(group, {}).update(values)
    dump_yaml_atomic(path, all_labels)


def dump_yaml_atomic(path, value):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as tmp:
        try:
            yaml_format().dump(value, tmp)
            tmp.flush()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
