import os
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from qp.agent.chat import ChatSession
from qp.agent.compare import module_diff
from qp.agent.deps import AssistantDeps
from qp.agent.generate import generator_agent
from qp.engine.runner import run
from qp.io.cases_yaml import find_module
from tests.agent_helpers import script

pytestmark = pytest.mark.e2e
SEED = Path(__file__).resolve().parents[3] / "cases/order.yaml"


def boundaries(seed):
    covered = next(r for r in seed if r["title"] == "下单 quantity=1")
    anchor = next(r["id"] for r in seed if r["title"] == "删除后查单")
    return {
        "summary": "补测 quantity 边界",
        "covered": [{"point": "quantity=1 → 201", "case_id": covered["id"]}],
        "drafts": [
            {
                "key": f"q{q}",
                "action": "create",
                "insert_after": anchor,
                "coverage": f"quantity={q} → {status}",
                "basis": "OrderCreate.quantity minimum=1 maximum=99",
                "case": {
                    "title": f"下单 quantity={q}",
                    "method": "POST",
                    "path": "/orders",
                    "body": {"quantity": q, "product": "book"},
                    "headers": covered["headers"],
                    "assertions": [{"type": "status_eq", "expected": status}],
                },
            }
            for q, status in [(0, 422), (99, 201), (100, 422)]
        ],
    }


async def test_live_boundary_drafts(invoke, session_factory):
    url = os.getenv("QP_E2E_SUT_URL")
    if not url:
        pytest.skip("set QP_E2E_SUT_URL to a running shop")
    await invoke(
        "service",
        "add",
        "--name",
        "shop",
        "--base-url",
        url,
        "--openapi-url",
        url + "/openapi.json",
    )
    await invoke("import", SEED, "--no-write-back")
    async with session_factory() as s:
        module, _ = await find_module(s, "order", "shop")
    before = await run(session_factory, module_id=module.id, scope="module")
    assert before.passed == before.total == 12
    generated = boundaries(YAML().load(SEED)["cases"])
    generator, _ = script(
        [
            ("list_cases", {}),
            ("get_endpoint_spec", {"method": "POST", "path": "/orders"}),
            generated,
        ]
    )
    model, _ = script(
        [
            ("draft_cases", {"instruction": "补测 quantity 的边界值"}),
            ("save_cases", {"batch_id": "b1"}),
            "保存成功",
        ]
    )
    chat = ChatSession(AssistantDeps(session_factory=session_factory, module="order"), model=model)
    with generator_agent.override(model=generator):
        (approval,) = (await chat.send("补测 quantity 的边界值")).approvals
    assert not approval.batch.warnings
    await chat.resolve({approval.tool_call_id: True})
    after = await run(session_factory, module_id=module.id, scope="module")
    assert after.passed == after.total == 15
    assert [r.case_snapshot["title"] for r in after.results[-5:]] == [
        "删除后查单",
        "下单 quantity=0",
        "下单 quantity=99",
        "下单 quantity=100",
        "删除账号",
    ]
    diff = await module_diff(session_factory, module.id)
    assert diff.a.id == before.id and diff.b.id == after.id
    assert {r.title for r in diff.added} == {f"下单 quantity={q}" for q in (0, 99, 100)}
    assert not (diff.modified or diff.changed or diff.removed)

    if fault_url := os.getenv("QP_E2E_FAULT_URL"):
        # Keep the normal SUT available throughout the comparison.
        await run(session_factory, module_id=module.id, scope="module", base_url=fault_url)
        fault = await module_diff(session_factory, module.id)
        assert fault.b.passed == 14 and fault.b.failed == 1
        (change,) = fault.changed
        assert (change.title, change.before, change.after) == ("下单 quantity=99", "pass", "fail")
        (failed,) = change.failed_assertions
        assert (failed.type, failed.expected, failed.actual) == ("status_eq", 201, 400)
        assert not (
            fault.added
            or fault.removed
            or fault.modified
            or fault.skip_roots
            or fault.still_failing
        )
