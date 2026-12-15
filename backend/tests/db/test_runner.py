from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select

from qp.db.models import Case, Module, Result, Run, Service
from qp.engine.runner import run


@pytest.fixture
async def module_cases(session_factory):
    async with session_factory.begin() as s:
        service = Service(name="shop", base_url="https://shop")
        s.add(service)
        await s.flush()
        module = Module(name="order", service_id=service.id)
        s.add(module)
        await s.flush()
        cases = [
            Case(
                id=str(uuid4()),
                module_id=module.id,
                position=i,
                title=str(i),
                path="/",
                method="GET",
                headers={"token": "{{unknown}}"} if i == 1 else {},
            )
            for i in range(3)
        ]
        s.add_all(cases)
        return module.id, [c.id for c in cases]


@pytest.mark.parametrize(
    ("scope", "positions"), [("module", [0, 1, 2]), ("from", [1, 2]), ("single", [1])]
)
async def test_snapshot_progress_and_scope(
    scope, positions, module_cases, session_factory, respx_mock
):
    module, ids = module_cases
    respx_mock.get("https://override/").respond(200) if scope != "single" else None
    seen = []

    async def progress(event):
        async with session_factory.begin() as s:
            saved = (await s.scalars(select(Result).order_by(Result.position))).all()
            assert len(saved) == len(seen) + 1
            seen.append(event.position)
            (await s.get(Case, ids[2])).title = "edited"

    result = await run(
        session_factory,
        module_id=module if scope != "single" else None,
        scope=scope,
        case_id=ids[1] if scope != "module" else None,
        on_progress=progress,
        base_url="https://override",
    )
    assert seen == positions and [r.position for r in result.results] == positions
    assert result.pass_rate == (len(positions) - 1) / len(positions)
    assert result.errored == (scope == "single") and result.skipped == (scope != "single")
    async with session_factory() as s:
        row = await s.get(Run, result.id)
        assert row.is_report == (scope == "module") and row.base_url == "https://override"
        assert (
            row.total == len(positions)
            and row.status == "finished"
            and len(row.run_vars_seed["run_id"]) == 12
        )
        if scope != "single":
            assert result.results[-1].case_snapshot["title"] == "2"


async def test_progress_exception_keeps_result(module_cases, session_factory, respx_mock):
    module, _ = module_cases
    respx_mock.get("https://shop/").respond(200)

    def stop(event):
        raise RuntimeError("interrupted")

    with pytest.raises(RuntimeError, match="interrupted"):
        await run(session_factory, module_id=module, scope="module", on_progress=stop)
    async with session_factory() as s:
        row = (await s.scalars(select(Run))).one()
        assert (
            row.status == "error"
            and row.passed == 1
            and row.finished_at
            and "interrupted" in row.error
        )


async def test_network_error_continues(module_cases, session_factory, respx_mock):
    module, _ = module_cases
    respx_mock.get("https://shop/").mock(
        side_effect=[httpx.ConnectError("offline"), httpx.Response(200)]
    )
    result = await run(session_factory, module_id=module, scope="module")
    assert [r.status for r in result.results] == ["error", "skip", "pass"]
