async def test_router_errors(client):
    missing = await client.get("/unknown")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    wrong_method = await client.post("/healthz")
    assert wrong_method.status_code == 405
    assert wrong_method.json()["error"]["code"] == "method_not_allowed"
    assert "GET" in wrong_method.headers["allow"]


async def test_internal_error_envelope(app, client, account_with_token):
    _, headers = await account_with_token()
    app.state.bugs = {"product_no_maxlen"}
    response = await client.post(
        "/orders", headers=headers, json={"product": "a" * 65, "quantity": 1}
    )
    assert response.status_code == 500
    assert response.json() == {"error": {"code": "internal_error"}}
