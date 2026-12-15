import httpx
import pytest

from qp.engine.assertions import NON_JSON
from qp.engine.http import build_request, send
from qp.engine.models import CaseSpec


def case(**changes):
    return CaseSpec(**({"title": "request", "method": "POST", "path": "/p"} | changes))


def test_build():
    spec = case(
        path="/p/{id}",
        path_params={"id": "{{id}}"},
        query={"tags": [1, True], "none": None},
        headers={"a": None, "B": "{{id}}"},
        assertions=[{"type": "json_eq", "path": "", "expected": "{{n}}"}],
    )
    req, rules, missing = build_request(
        spec, "https://shop/api/", {"A": "{{absent}}", "b": "old"}, {"id": "a/b", "n": 1}
    )
    assert req["url"] == "https://shop/api/p/a%2Fb"
    assert req["headers"] == {"B": "a/b"} and req["query"] == {"tags": ["1", "true"]}
    assert rules[0].expected == 1 and not missing


@pytest.mark.parametrize(
    "changes",
    [{"headers": {"x": []}}, {"query": {"p": [{}]}}, {"path": "/{x}", "path_params": {"x": True}}],
)
def test_bad_request(changes):
    with pytest.raises(ValueError):
        build_request(case(**changes), "https://shop", {}, {})


@pytest.mark.parametrize(
    ("changes", "content"),
    [({}, b""), ({"body_type": "json"}, b"null"), ({"body": {"a": 1}}, b'{"a":1}')],
)
async def test_body(changes, content, respx_mock):
    route = respx_mock.post("https://shop/p").respond(204)
    req, _, _ = build_request(case(**changes), "https://shop", {}, {})
    async with httpx.AsyncClient() as client:
        record, body = await send(client, req)
    assert (
        route.calls.last.request.content == content and record["body"] is None and body is NON_JSON
    )


@pytest.mark.parametrize(("value", "json_body"), [("text", False), ("x" * 70000, True)])
async def test_response(value, json_body, respx_mock):
    response = httpx.Response(200, json=value) if json_body else httpx.Response(200, text=value)
    respx_mock.post("https://shop/p").mock(return_value=response)
    async with httpx.AsyncClient() as client:
        record, body = await send(client, build_request(case(), "https://shop", {}, {})[0])
    assert record["body_truncated"] is json_body
    if json_body:
        assert body == value and len(record["body"].encode()) <= 65536
    else:
        assert body is NON_JSON and record["body"] == "text"


@pytest.mark.parametrize("error", [httpx.ConnectError, httpx.ReadTimeout])
async def test_network_errors(error, respx_mock):
    respx_mock.post("https://shop/p").mock(side_effect=error("offline"))
    async with httpx.AsyncClient() as client:
        with pytest.raises(error):
            await send(client, build_request(case(), "https://shop", {}, {})[0])
