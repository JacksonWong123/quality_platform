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


async def test_update_and_delete(client, account_with_token):
    _, headers = await account_with_token()
    created = await client.post("/orders", headers=headers, json={"product": "book", "quantity": 1})
    path = f"/orders/{created.json()['data']['id']}"
    changes = {"quantity": 99, "remark": "gift", "status": "cancelled"}
    updated = await client.patch(path, headers=headers, json=changes)
    assert updated.status_code == 200
    order = updated.json()["data"]
    for field, value in changes.items():
        assert order[field] == value
    assert (await client.get(path, headers=headers)).json()["data"] == order
    cleared = await client.patch(path, headers=headers, json={"remark": None, "status": "created"})
    assert cleared.json()["data"]["remark"] is None
    assert cleared.json()["data"]["quantity"] == 99
    removed = await client.delete(path, headers=headers)
    assert removed.status_code == 204
    assert removed.content == b""
    assert (await client.get(path, headers=headers)).status_code == 404


@pytest.mark.parametrize(
    "patch",
    [
        {},
        {"status": "paid"},
        {"status": None},
        {"quantity": None},
        {"quantity": 100},
        {"quantity": "5"},
        {"quantity": 0},
        {"quantity": 5.0},
        {"remark": "x" * 201},
        {"product": "new"},
    ],
)
async def test_invalid_patch(client, account_with_token, patch):
    _, headers = await account_with_token()
    order = await client.post("/orders", headers=headers, json={"product": "book", "quantity": 5})
    path = f"/orders/{order.json()['data']['id']}"
    response = await client.patch(path, headers=headers, json=patch)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    assert (await client.get(path, headers=headers)).json() == order.json()


async def test_missing_and_foreign_order(client, account_with_token):
    _, owner = await account_with_token()
    _, other = await account_with_token("other@example.org")
    order = await client.post("/orders", headers=owner, json={"product": "book", "quantity": 5})
    path = f"/orders/{order.json()['data']['id']}"
    for target in (path, "/orders/999"):
        for method, args in (("GET", {}), ("PATCH", {"json": {"quantity": 1}}), ("DELETE", {})):
            denied = await client.request(method, target, headers=other, **args)
            assert denied.status_code == 404
            assert denied.json()["error"]["code"] == "order_not_found"
    assert (await client.get(path, headers=owner)).json() == order.json()


@pytest.mark.parametrize(
    ("method", "path", "args"),
    [
        ("GET", "/orders", {}),
        ("POST", "/orders", {"json": {"product": "x", "quantity": 1}}),
        ("GET", "/orders/1", {}),
        ("PATCH", "/orders/1", {"json": {"quantity": 1}}),
        ("DELETE", "/orders/1", {}),
    ],
)
async def test_requires_auth(client, method, path, args):
    response = await client.request(method, path, **args)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "missing_token"
    assert response.headers["www-authenticate"] == "Bearer"
