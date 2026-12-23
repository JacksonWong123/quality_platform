import json

import httpx
import pytest

from qp.eval.catalog import Bug, Catalog, load_catalog
from qp.eval.generators import ModelGenerator
from qp.eval.pipeline import evaluate
from qp.eval.results import read_run
from qp.eval.tasks import FIXTURE, EvalTask
from tests.agent_helpers import script


@pytest.mark.parametrize("generation_error", [False, True])
async def test_generate_apply_execute_and_restore(
    session_factory, tmp_path, generation_error, monkeypatch
):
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
    fixed = {
        "key": "fixed",
        "action": "create",
        "coverage": "fixed product",
        "basis": "maximum=99",
        "case": {
            "title": "fixed product",
            "method": "POST",
            "path": "/orders",
            "body": {"product": "fixed", "quantity": 99},
            "assertions": [{"type": "status_eq", "expected": 201}],
        },
    }
    listing = {
        "key": "listing",
        "action": "create",
        "coverage": "list after boundary",
        "basis": "list",
        "case": {
            "title": "list orders",
            "method": "GET",
            "path": "/orders",
            "assertions": [{"type": "json_eq", "path": "data.total", "expected": 1}],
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

    placed = set()

    def handler(request):
        if request.url.path == "/openapi.json":
            return httpx.Response(200, json=json.loads(FIXTURE.read_text()))
        assert request.url.path == "/orders"
        faulty = sut.history[-1] == "reject_99"
        if request.method == "GET":
            # The fault leaves the list empty: visible outside POST /orders only.
            return httpx.Response(200, json={"data": {"total": 0 if faulty else 1}})
        body = json.loads(request.content)
        assert body["quantity"] == 99
        if body["product"] == "fixed":
            # A fixed product can only be ordered once: the case cannot be rerun.
            status = 409 if "fixed" in placed else 201
            placed.add("fixed")
            return httpx.Response(status, json={"data": {"id": 2, "account_id": 1}})
        return httpx.Response(400 if faulty else 201, json={"data": {"id": 1, "account_id": 1}})

    model, _ = script(
        []
        if generation_error
        else [
            ("list_cases", {}),
            ("get_endpoint_spec", {"method": "POST", "path": "/orders"}),
            {"summary": "boundary", "covered": [], "drafts": [draft, fixed, listing]},
        ]
    )
    out = tmp_path / "results"
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        catalog = Catalog({bug.name: bug})
        # Recorded as the current catalog's, so the rescore below can reuse detections.
        catalog.fingerprint = load_catalog().fingerprint
        await evaluate(
            factory=session_factory,
            controller=sut,
            base_url="http://sut",
            client=client,
            generator=ModelGenerator(model),
            model="function",
            tasks=[task],
            catalog=catalog,
            bugs=[bug.name],
            unavailable=[],
            repeat=1,
            concurrency=1,
            out=out,
        )
    manifest, samples, baseline = read_run(out)
    # The clean recheck after every fault run adds one more clean configuration.
    assert sut.history == [None, "reject_99", None, None]
    assert len(baseline) == len(samples) == 1
    assert manifest["notes"] == {"reject_99": "n"}
    sample = samples[0]
    assert (out / sample["trace"]).exists()
    if generation_error:
        assert sample["hits"] == []
        assert sample["error_stage"] == "generation_error"
        assert any(i["event"] == "generation_error" for i in sample["issues"])
    else:
        ids = sample["case_ids"]
        assert sample["hits"] == ["q99"]
        assert sample["draft_status"] == {"boundary": "pass", "fixed": "pass", "listing": "pass"}
        # The fixed order fails every run after the first one, the recheck included.
        assert sample["unrepeatable"] == [ids["fixed"]]
        assert sample["recheck_errors"][ids["fixed"]]["http_status"] == 409
        assert sample["metrics"]["unrepeatable"] == 1
        assert sample["detections"]["reject_99"] == [ids["boundary"]]
        assert sample["indirect"]["reject_99"] == [ids["listing"]]
        assert any(i["event"] == "unrepeatable" for i in sample["issues"])
        row = manifest["matrix"]["reject_99"]
        assert (row["added"], row["added_hits"], row["indirect"]) == (True, 1, 0)
        assert set(sample["run_ids"]) == {"clean", "reject_99", "recheck"}
        assert sample["tools"] == ["list_cases", "get_endpoint_spec(POST /orders)"]

    assert (out / "executions.jsonl").exists()
    if not generation_error:
        # Rendered expectations are kept so the matcher compares like with like.
        record = json.loads((out / "executions.jsonl").read_text().splitlines()[-1])
        assert any(r["assertion_results"] for r in record["results"])
    assert len(manifest["catalog"]) == 64
    from qp.eval.rescore import rescore

    task.points[0].request.body["quantity"] = 98
    import qp.eval.rescore as rescore_module

    for use_db in (False, True):
        new = tmp_path / str(use_db)
        # Pretend the source is committed: executions recovered from the database are still
        # no archive a commit can reproduce.
        monkeypatch.setattr(rescore_module, "source_dirty", lambda path: False)
        if use_db:
            (out / "executions.jsonl").unlink()
        await rescore(out, new, [task], session_factory if use_db else None)
        updated, rows, bases = read_run(new)
        assert bases == baseline
        assert updated["rescored"]["from"] == str(out)
        assert updated["rescored"]["source_dirty"] is use_db
        assert updated["rescored"]["executions"] == ("database" if use_db else "archive")
        # A rescored run is labelled apart from its source.
        assert updated["rescored"]["from_id"] == manifest["id"] != updated["id"]
        # The model run checks its reference corpus, which no longer hits the changed point.
        assert manifest["reference_failures"] == []
        assert updated["reference_failures"] == ["boundary-reference"]
        assert updated["matrix"] == manifest["matrix"]
        assert updated["tasks"] != manifest["tasks"]
        assert updated["stale_references"] == []
        assert rows[0]["hits"] == []
        assert rows[0]["detections"] == sample["detections"]
        if use_db:
            assert rows == read_run(tmp_path / "False")[1]
            assert (new / "executions.jsonl").read_bytes() == (
                tmp_path / "False/executions.jsonl"
            ).read_bytes()
    (out / "manifest.json").write_text(json.dumps({**manifest, "catalog": "changed"}))
    with pytest.raises(ValueError, match="catalog"):
        await rescore(out, tmp_path / "bad", [task])


async def test_quota_aborts_before_execution(session_factory, tmp_path):
    from pydantic_ai.exceptions import ModelQuotaExceededError

    from qp.eval.generators import EvaluationAborted
    from qp.eval.tasks import TASKS, load_tasks

    class Controller:
        history = []

        async def configure(self, name):
            self.history.append(name)
            return {"known": {}}

    class Generator:
        attempts = 0

        async def generate(self, *args):
            self.attempts += 1
            raise ModelQuotaExceededError("test", "quota")

    sut = Controller()
    generator = Generator()

    def handler(request):
        assert request.url.path == "/openapi.json"
        return httpx.Response(200, json=json.loads(FIXTURE.read_text()))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(EvaluationAborted):
            await evaluate(
                factory=session_factory,
                controller=sut,
                client=client,
                base_url="http://sut",
                generator=generator,
                model="function",
                tasks=load_tasks(TASKS)[:1],
                catalog={},
                bugs=[],
                unavailable=[],
                repeat=3,
                concurrency=1,
                out=tmp_path,
            )
    assert generator.attempts == 1
    assert sut.history == [None, None]
    assert list((tmp_path / "traces").glob("*-reference.json"))
    assert not (tmp_path / "manifest.json").exists()
    assert not (tmp_path / "report.md").exists()
