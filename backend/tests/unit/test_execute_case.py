import httpx
import pytest

from qp.engine.models import CaseSpec
from qp.engine.runner import Context, execute_case


def spec(**changes):
    return CaseSpec(title="run", path="/", method="GET", **changes)


@pytest.mark.parametrize(
    ("scope", "status"), [("module", "skip"), ("from", "skip"), ("single", "error")]
)
async def test_missing(scope, status, respx_mock):
    async with httpx.AsyncClient() as client:
        out = await execute_case(
            spec(headers={"x": "{{token}}"}), {}, Context("https://shop", {}, scope, client)
        )
    assert out.status == status and out.missing_vars == ["token"] and not respx_mock.calls
    if scope == "single":
        assert "--from" in out.error


@pytest.mark.parametrize(
    ("required", "expected", "status"),
    [(True, 200, "fail"), (False, 500, "fail"), (False, 200, "pass")],
)
async def test_extract(required, expected, status, respx_mock):
    respx_mock.get("https://shop/").respond(200, json={"id": 42})
    case = spec(
        assertions=[
            {"type": "status_eq", "expected": expected},
            {"type": "json_exists", "path": "id"},
        ],
        extract=[{"var": "x", "path": "id"}, {"var": "y", "path": "absent", "required": required}],
    )
    variables = {"x": 1}
    async with httpx.AsyncClient() as client:
        out = await execute_case(case, variables, Context("https://shop", {}, "module", client))
    assert out.status == status and len(out.assertion_results) == 2
    assert variables == {"x": 42 if status == "pass" else 1}
    if required:
        assert "absent" in out.error and not out.extracted


async def test_invalid_type_precedes_skip(respx_mock):
    async with httpx.AsyncClient() as client:
        result = await execute_case(
            spec(headers={"x": [], "y": "{{missing}}"}),
            {},
            Context("https://shop", {}, "module", client),
        )
    assert result.status == "error" and not respx_mock.calls


async def test_transport_error(respx_mock):
    respx_mock.get("https://shop/").mock(side_effect=httpx.ConnectError("offline"))
    async with httpx.AsyncClient() as client:
        result = await execute_case(spec(), {}, Context("https://shop", {}, "module", client))
    assert result.status == "error" and "offline" in result.error
