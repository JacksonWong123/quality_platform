import json
import os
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
