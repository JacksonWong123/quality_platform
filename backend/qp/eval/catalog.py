from pydantic import TypeAdapter

from qp.engine.models import Model
from qp.eval.tasks import ROOT, read_yaml


class Bug(Model):
    name: str
    endpoints: list[str]
    summary: str
    source: str
    implemented: bool = True
    note: str | None = None


def load_catalog(path=ROOT / "evals/bugs.yaml"):
    rows = TypeAdapter(list[Bug]).validate_python(read_yaml(path))
    catalog = {b.name: b for b in rows}
    if len(catalog) != len(rows):
        raise ValueError("duplicate catalog entry")
    return catalog


def verify_catalog(catalog, health):
    expected = {b.name: b.endpoints for b in catalog.values() if b.implemented}
    if health.get("known") != expected:
        raise ValueError("SUT /healthz known differs from evals/bugs.yaml")
