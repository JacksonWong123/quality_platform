async def test_health(client, app):
    assert (await client.get("/healthz")).json() == {"status": "ok", "bugs": []}
    app.state.bugs.add("reject_99")
    assert (await client.get("/healthz")).json()["bugs"] == ["reject_99"]


async def test_health_is_hidden(client):
    assert "/healthz" not in (await client.get("/openapi.json")).json()["paths"]
