from urllib.parse import quote

import httpx

from qp.engine.assertions import NON_JSON
from qp.engine.models import PATH_PARAM, CaseSpec
from qp.engine.render import render, stringify

BODY_LIMIT = 64 * 1024


def scalar(value):
    if isinstance(value, (dict, list)):
        raise ValueError(f"Expected a scalar, received {type(value).__name__}")
    return stringify(value)


def build_request(case: CaseSpec, base_url: str, common_headers: dict, variables: dict):
    headers = {}
    for name, value in (*common_headers.items(), *case.headers.items()):
        if value is None:
            headers.pop(name.lower(), None)
        else:
            headers[name.lower()] = (name, value)
    fields, missing = render(
        {
            "path_params": case.path_params,
            "query": case.query,
            "headers": {name: value for name, value in headers.values()},
            "body": case.body,
            "expected": [getattr(rule, "expected", None) for rule in case.assertions],
        },
        variables,
    )

    def path_value(match):
        value = fields["path_params"][match[1]]
        if isinstance(value, bool) or not isinstance(value, (str, int, float)):
            raise ValueError(f"Invalid path parameter {match[1]}")
        return quote(str(value), safe="")

    path = PATH_PARAM.sub(path_value, case.path)
    query = {}
    for name, value in fields["query"].items():
        if isinstance(value, list):
            query[name] = [scalar(v) for v in value if v is not None]
        elif value is not None:
            query[name] = scalar(value)
    rules = [
        rule.model_copy(update={"expected": expected}) if hasattr(rule, "expected") else rule
        for rule, expected in zip(case.assertions, fields["expected"], strict=True)
    ]
    request = {
        "method": case.method,
        "url": base_url.rstrip("/") + path,
        "query": query,
        "headers": {k: scalar(v) for k, v in fields["headers"].items()},
        "body_type": case.body_type,
        "body": fields["body"],
    }
    return request, rules, missing


async def send(client: httpx.AsyncClient, request: dict):
    headers = httpx.Headers(request["headers"])
    content = None
    if request["body_type"] == "json":
        content = stringify(request["body"]).encode()
        headers.setdefault("content-type", "application/json")
    http_request = httpx.Request(
        request["method"],
        request["url"],
        params=request["query"] or None,
        headers=headers,
        content=content,
    )
    response = await client.send(http_request)
    body = NON_JSON
    stored = None
    if response.content:
        try:
            body = response.json()
            stored = body
        except (ValueError, UnicodeError):
            stored = response.text
    data = stringify(stored).encode()
    truncated = len(data) > BODY_LIMIT
    if truncated:
        stored = data[:BODY_LIMIT].decode("utf-8", errors="ignore")
    return {
        "status": response.status_code,
        "headers": dict(response.headers),
        "body": stored,
        "body_truncated": truncated,
    }, body
