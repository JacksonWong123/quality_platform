import pytest

from sut.schemas import OrderCreate, OrderPatch

CREATE_ROWS = [
    ("accept_100", {"quantity": 100}, 201),
    ("create_qty_zero_ok", {"quantity": 0}, 201),
    ("create_qty_negative_ok", {"quantity": -10}, 201),
    ("create_qty_negative_ok", {"quantity": -1}, 201),
    ("quantity_lax_type", {"quantity": "5"}, 201),
    ("quantity_lax_type", {"quantity": "1"}, 201),
    ("quantity_lax_type", {"quantity": "99"}, 201),
    ("product_no_maxlen", {"product": "a" * 65}, 500),
]
PATCH_ROWS = [
    ("update_qty_unchecked", {"quantity": -10}, 200),
    ("update_qty_unchecked", {"quantity": -1}, 200),
    ("update_qty_unchecked", {"quantity": 0}, 200),
    ("status_unvalidated", {"status": 2}, 200),
    ("status_unvalidated", {"status": 1}, 200),
    ("status_unvalidated", {"status": 3}, 500),
    ("status_unvalidated", {"status": 0}, 500),
    ("status_unvalidated", {"status": -1}, 500),
    ("status_unvalidated", {"status": 2**64}, 500),
    ("status_unvalidated", {"status": True}, 422),
    ("status_unvalidated", {"status": False}, 422),
    ("status_unvalidated", {"status": "deleted"}, 500),
    ("status_unvalidated", {"status": "shipped"}, 500),
    ("status_unvalidated", {"status": "paid"}, 500),
]


@pytest.mark.parametrize("name,body,mutated", CREATE_ROWS + PATCH_ROWS)
async def test_validation_isolation(client, app, account_with_token, name, body, mutated):
    from sut.bugs import KNOWN_BUGS

    assert name in KNOWN_BUGS
    _, headers = await account_with_token()
    valid = {"product": "book", "quantity": 1}
    created = await client.post("/orders", json=valid, headers=headers)
    order = f"/orders/{created.json()['data']['id']}"
    for enabled in [None, *sorted(KNOWN_BUGS)]:
        app.state.bugs = {enabled} if enabled else set()
        if (name, body, mutated) in CREATE_ROWS:
            response = await client.post("/orders", json=valid | body, headers=headers)
        else:
            response = await client.patch(order, json=body, headers=headers)
        assert response.status_code == (mutated if enabled == name else 422), enabled
        if enabled == "status_unvalidated" and response.status_code == 200:
            expected = {1: "created", 2: "cancelled"}[body["status"]]
            assert response.json()["data"]["status"] == expected
            saved = await client.get(order, headers=headers)
            assert saved.json()["data"]["status"] == expected


def test_quantity_constraints_outside_request():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        OrderCreate(product="book", quantity=0)
    with pytest.raises(ValidationError):
        OrderPatch(quantity=-10)


@pytest.mark.parametrize("enabled", ["patch_not_saved", "cancelled_undeletable", None])
async def test_order_lifecycle(client, app, account_with_token, enabled):
    _, headers = await account_with_token()
    app.state.bugs = {enabled} if enabled else set()
    order = await client.post("/orders", json={"product": "book", "quantity": 1}, headers=headers)
    path = f"/orders/{order.json()['data']['id']}"
    patched = await client.patch(path, json={"status": "cancelled"}, headers=headers)
    assert patched.json()["data"]["status"] == "cancelled"
    persisted = (await client.get(path, headers=headers)).json()["data"]["status"]
    assert persisted == ("created" if enabled == "patch_not_saved" else "cancelled")
    deleted = await client.delete(path, headers=headers)
    assert deleted.status_code == (409 if enabled == "cancelled_undeletable" else 204)


def test_registered_switches_have_behavior_cases():
    from test_access_mutations import ACCESS_ROWS

    from sut.bugs import KNOWN_BUGS

    registration = {
        "email_case_sensitive",
        "email_unvalidated",
        "reregister_deleted_email",
        "dup_email",
        "sqli_email",
    }
    lifecycle = {"reject_99", "patch_not_saved", "cancelled_undeletable", "sqli_product"}
    validation = {name for name, _, _ in CREATE_ROWS + PATCH_ROWS}
    access = {name for name, *_ in ACCESS_ROWS}
    assert KNOWN_BUGS == registration | lifecycle | validation | access
