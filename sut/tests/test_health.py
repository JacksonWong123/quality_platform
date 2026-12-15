async def test_health(client, app):
    from sut.bugs import BUGS

    health = (await client.get("/healthz")).json()
    assert health == {
        "status": "ok",
        "bugs": [],
        "known": {k: list(v.endpoints) for k, v in BUGS.items()},
    }
    app.state.bugs.add("reject_99")
    assert (await client.get("/healthz")).json()["bugs"] == ["reject_99"]


async def test_health_is_hidden(client):
    assert "/healthz" not in (await client.get("/openapi.json")).json()["paths"]
