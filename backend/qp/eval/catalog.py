import hashlib
import subprocess

from pydantic import TypeAdapter

from qp.engine.models import Model
from qp.eval.tasks import ROOT, parse_yaml
from qp.io.cases_yaml import yaml_format


class Bug(Model):
    name: str
    endpoints: list[str]
    summary: str
    source: str
    implemented: bool = True
    note: str | None = None
    # Other endpoints where the fault becomes visible, e.g. a read after a lost write.
    observed_at: list[str] = []


def scope(bug):
    return {*bug.endpoints, *bug.observed_at}


class Catalog(dict):
    """Switches by name, with the fingerprint of the bytes they were parsed from."""

    fingerprint = ""


def load_catalog(path=ROOT / "evals/bugs.yaml"):
    data = path.read_bytes()
    rows = TypeAdapter(list[Bug]).validate_python(parse_yaml(data))
    catalog = Catalog((b.name, b) for b in rows)
    if len(catalog) != len(rows):
        raise ValueError("duplicate catalog entry")
    catalog.fingerprint = hashlib.sha256(data).hexdigest()
    return catalog


def git_show(sha):
    return subprocess.check_output(["git", "show", f"{sha}:evals/bugs.yaml"], cwd=ROOT)


def catalog_at(sha, expected, show=git_show):
    """The fault catalog a past run used, read from its commit and checked against its hash."""
    raw = show(sha)
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"catalog at {sha} differs from the run's catalog hash")
    rows = TypeAdapter(list[Bug]).validate_python(yaml_format().load(raw.decode()))
    return {b.name: b for b in rows}


def definitions_of(catalog):
    return {name: bug.model_dump(mode="json") for name, bug in catalog.items()}


def changed_bugs(old, new, names):
    """Switches whose definition changed; a note only explains a switch, so it is ignored."""

    def definition(catalog, name):
        entry = catalog.get(name)
        return entry and entry.model_dump(exclude={"note"})

    return sorted(n for n in names if definition(old, n) != definition(new, n))


def verify_catalog(catalog, health):
    expected = {b.name: b.endpoints for b in catalog.values() if b.implemented}
    if health.get("known") != expected:
        raise ValueError("SUT /healthz known differs from evals/bugs.yaml")
