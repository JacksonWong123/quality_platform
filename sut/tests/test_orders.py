import pytest

from sut.models import Order


@pytest.mark.parametrize("quantity", [1, 99])
async def test_create(client, account_with_token, quantity):
    account, headers = await account_with_token()
    response = await client.post(
        "/orders", headers=headers, json={"product": "book", "quantity": quantity}
    )
    assert response.status_code == 201
    order = response.json()["data"]
    assert set(order) == {
        "id",
        "account_id",
        "product",
        "quantity",
        "status",
        "remark",
        "created_at",
        "updated_at",
    }
    assert order["quantity"] == quantity
    assert order["account_id"] == account["id"]
    assert order["status"] == "created"
    assert order["remark"] is None
    found = await client.get(f"/orders/{order['id']}", headers=headers)
    assert found.json()["data"] == order


@pytest.mark.parametrize(
    "changes",
    [
        {"quantity": 0},
        {"quantity": 100},
        {"quantity": "5"},
        {"quantity": 5.0},
        {"quantity": True},
        {"product": ""},
        {"product": "a" * 65},
        {"remark": "a" * 201},
        {"status": "created"},
    ],
)
async def test_invalid_order(client, account_with_token, changes):
    _, headers = await account_with_token()
    response = await client.post(
        "/orders",
        headers=headers,
        json={
            "product": "book",
            "quantity": 1,
            **changes,
        },
    )
    assert response.status_code == 422
    assert "detail" in response.json()


async def test_list(client, account_with_token):
    _, first = await account_with_token()
    _, second = await account_with_token("second@example.org")
    assert (await client.get("/orders", headers=first)).json()["data"] == {"items": [], "total": 0}
    own = []
    for headers in (first, second, first):
        order = await client.post(
            "/orders", headers=headers, json={"product": "book", "quantity": 5}
        )
        if headers == first:
            own.append(order.json()["data"])
    response = await client.get("/orders", headers=first)
    assert response.json()["data"] == {"items": own, "total": 2}


async def test_orders_survive_soft_delete(app, client, account_with_token):
    account, headers = await account_with_token()
    created = await client.post("/orders", headers=headers, json={"product": "book", "quantity": 2})
    order_id = created.json()["data"]["id"]
    assert (await client.delete(f"/accounts/{account['id']}", headers=headers)).status_code == 204
    async with app.state.sessions() as session:
        order = await session.get(Order, order_id)
        assert order.account_id == account["id"]
        assert order.product == "book"
