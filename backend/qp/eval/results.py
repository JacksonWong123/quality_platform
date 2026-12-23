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
SCORER_VERSION = 4
PACKAGE = Path(__file__).resolve().parents[1]
REPO = PACKAGE.parents[1]
# Modules that decide scores, and the orchestration that turns recorded executions into
# result rows. Everything in qp they import counts as scoring code too, except NOT_SCORING.
SCORING_ROOTS = (
    "eval/attribution",
    "eval/catalog",
    "eval/facts",
    "eval/match",
    "eval/metrics",
    "eval/tasks",
    "eval/pipeline",
    "eval/rescore",
)
# Imported by scoring code but never deciding a score: each with the reason it is left out.
NOT_SCORING = {
    "config": "读取连接配置",
    "db/session": "建立数据库连接",
    "engine/runner": "在线执行用例；执行结果按 executions 的记录评分",
    "eval/generators": "生成草稿，是被评测的对象",
    "eval/report": "把已存结果写成 report.md，每次渲染时重算，不写回结果",
    "eval/results": "结果读写、评分版本和来源记录本身",
    "eval/sut": "启动被测服务和切换故障开关",
    "eval/workspace": "在线运行时建库建模块；重评分只用它的数据类",
}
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
    skipped = {PACKAGE / f"{name}.py" for name in NOT_SCORING}
    pending = [PACKAGE / f"{name}.py" for name in SCORING_ROOTS]
    seen = set()
    while pending:
        path = pending.pop()
        if path not in seen and path not in skipped:
            seen.add(path)
            pending.extend(qp_imports(path))
    return sorted(seen)


def scorer_fingerprint():
    digest = hashlib.sha256()
    for path in scoring_files():
        digest.update(path.relative_to(PACKAGE).as_posix().encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def inside(path, root=REPO):
    """`path` relative to the repository, or None when it lies outside it."""
    try:
        return Path(path).resolve().relative_to(Path(root).resolve())
    except ValueError:
        return None


def git_lines(root, *args):
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    return None if done.returncode else done.stdout.strip()


def dirty_worktree(root=REPO, exclude=()):
    """Whether anything a run could read differs from HEAD, untracked files included, so the
    recorded commit cannot reproduce it. Outputs, the paths in `exclude` (what this command
    writes) and ignored files do not count."""
    own = [rel.as_posix() for path in exclude if (rel := inside(path, root)) is not None]
    excluded = [f":(exclude){path}" for path in [*OUTPUTS, *own]]
    status = git_lines(root, "status", "--porcelain", "--untracked-files=all", "--", ".", *excluded)
    return status is None or bool(status)


def source_dirty(path, root=REPO):
    """Whether a result directory read as input differs from what HEAD holds for it: edited,
    untracked, ignored or outside the repository all mean no commit can reproduce it."""
    rel = inside(path, root)
    if rel is None:
        return True
    tracked = git_lines(root, "ls-files", "--", rel.as_posix())
    status = git_lines(
        root, "status", "--porcelain", "--untracked-files=all", "--ignored", "--", rel.as_posix()
    )
    return not tracked or status is None or bool(status)


def provenance(root=REPO, exclude=()):
    sha = git_lines(root, "rev-parse", "HEAD") or ""
    return {"git_sha": sha, "dirty": dirty_worktree(root, exclude)}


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
