import json
from types import SimpleNamespace

from qp.eval.tasks import FIXTURE, ROOT, read_yaml
from qp.eval.workspace import create_workspace
from qp.io.cases_yaml import parse_document


async def test_isolated_seed(session_factory):
    seed = parse_document(read_yaml(ROOT / "cases/order.yaml")).cases
    task = SimpleNamespace(module="order", seed_cases=lambda: seed)
    doc = json.loads(FIXTURE.read_text())
    a = await create_workspace(session_factory, task, doc, "http://sut")
    b = await create_workspace(session_factory, task, doc, "http://sut")
    assert a.module_id != b.module_id
    assert {c.id for c in a.seed}.isdisjoint(c.id for c in b.seed)
    assert {c.id for c in a.seed}.isdisjoint(c.id for c in seed)
    assert [c.title for c in a.seed] == [c.title for c in seed]
