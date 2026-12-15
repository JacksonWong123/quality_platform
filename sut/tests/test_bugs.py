import pytest


@pytest.mark.parametrize("enabled", [True, False])
async def test_quantity_boundary(client, app, account_with_token, enabled):
    _, headers = await account_with_token()
    if enabled:
        app.state.bugs.add("reject_99")
    for quantity in (1, 98, 99):
        payload = {"product": "book", "quantity": quantity}
        created = await client.post("/orders", json=payload, headers=headers)
        if quantity == 1:
            path = f"/orders/{created.json()['data']['id']}"
        patched = await client.patch(path, json={"quantity": quantity}, headers=headers)
        if enabled and quantity == 99:
            for response in (created, patched):
                assert response.status_code == 400
                assert response.json() == {
                    "error": {
                        "code": "invalid_quantity",
                        "message": "quantity must be between 1 and 98",
                    }
                }
            assert (await client.get(path, headers=headers)).json()["data"]["quantity"] == 98
        else:
            assert created.status_code == 201
            assert patched.status_code == 200
            assert patched.json()["data"]["quantity"] == quantity
