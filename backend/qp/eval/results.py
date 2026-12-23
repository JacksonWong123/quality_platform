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
SCORER_VERSION = 1
SCORING_CODE = (
    "attribution.py",
    "facts.py",
    "match.py",
    "metrics.py",
    "pipeline.py",
    "rescore.py",
    "tasks.py",
)


SCORING_INPUTS = ("backend", "sut", "evals/tasks", "evals/seeds", "evals/bugs.yaml")


def scorer_fingerprint():
    digest = hashlib.sha256()
    for name in SCORING_CODE:
        digest.update(name.encode() + b"\0" + (Path(__file__).parent / name).read_bytes())
    return digest.hexdigest()


def dirty_worktree():
    """Whether the inputs of scoring differ from HEAD, so the recorded commit cannot reproduce
    a run. Baselines and labels are outputs and do not count."""
    status = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=no", "--", *SCORING_INPUTS],
        cwd=Path(__file__).resolve().parents[3],
        capture_output=True,
        text=True,
    )
    return status.returncode != 0 or bool(status.stdout.strip())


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
