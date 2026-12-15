import json

import httpx
import pytest

from qp.eval.catalog import Bug
from qp.eval.generators import ModelGenerator
from qp.eval.pipeline import evaluate
from qp.eval.results import read_run
from qp.eval.tasks import FIXTURE, EvalTask
from tests.agent_helpers import script


@pytest.mark.parametrize("generation_error", [False, True])
async def test_generate_apply_execute_and_restore(session_factory, tmp_path, generation_error):
    seed = tmp_path / "seed.yaml"
    seed.write_text("service: shop\nmodule: order\ncases: []\n")
    spec = {"method": "POST", "path": "/orders", "body": {"product": "book", "quantity": 99}}
    draft = {
        "key": "boundary",
        "action": "create",
        "coverage": "quantity=99",
        "basis": "maximum=99",
        "case": {
            "title": "upper boundary",
            **spec,
            "assertions": [{"type": "status_eq", "expected": 201}],
        },
    }
    task = EvalTask(
        id="boundary",
        module="order",
        seed=seed,
        instruction="补测数量上界",
        points=[
            {
                "id": "q99",
                "kind": "documented",
                "request": spec,
                "basis": "quantity maximum",
                "expect": {"status": 201},
            }
        ],
        bugs=["reject_99"],
        reference=[draft],
    )
    bug = Bug(
        name="reject_99", endpoints=["POST /orders"], summary="reject 99", source="test", note="n"
    )

    class Controller:
        history = []

        async def configure(self, name):
            self.history.append(name)
            return {"known": {"reject_99": bug.endpoints}, "bugs": [name] if name else []}

    sut = Controller()

    def handler(request):
        if request.url.path == "/openapi.json":
            return httpx.Response(200, json=json.loads(FIXTURE.read_text()))
        assert request.url.path == "/orders"
        assert json.loads(request.content)["quantity"] == 99
        return httpx.Response(
            400 if sut.history[-1] else 201, json={"data": {"id": 1, "account_id": 1}}
        )

    model, _ = script(
        []
        if generation_error
        else [
            ("list_cases", {}),
            ("get_endpoint_spec", {"method": "POST", "path": "/orders"}),
            {"summary": "boundary", "covered": [], "drafts": [draft]},
        ]
    )
    out = tmp_path / "results"
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await evaluate(
            factory=session_factory,
            controller=sut,
            base_url="http://sut",
            client=client,
            generator=ModelGenerator(model),
            model="function",
            tasks=[task],
            catalog={bug.name: bug},
            bugs=[bug.name],
            unavailable=[],
            repeat=1,
            concurrency=1,
            out=out,
        )
    manifest, samples, baseline = read_run(out)
    assert sut.history == [None, "reject_99", None]
    assert len(baseline) == len(samples) == 1
    assert manifest["notes"] == {"reject_99": "n"}
    sample = samples[0]
    assert (out / sample["trace"]).exists()
    if generation_error:
        assert sample["hits"] == []
        assert sample["error_stage"] == "generation_error"
        assert any(i["event"] == "generation_error" for i in sample["issues"])
    else:
        assert sample["hits"] == ["q99"]
        assert sample["draft_status"] == {"boundary": "pass"}
        assert manifest["matrix"]["reject_99"]["added"]
        assert sample["tools"] == ["list_cases", "get_endpoint_spec(POST /orders)"]
