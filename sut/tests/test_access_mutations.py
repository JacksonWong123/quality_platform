"""Access and persistence switches: one row per switch, checked against every config."""

import itertools
from dataclasses import dataclass

import pytest

from sut.bugs import KNOWN_BUGS

_serial = itertools.count()


@dataclass
class World:
    owner_id: int
    credentials: dict
    owner: dict
    other: dict
    account: str
    order: str


async def build(client, deleted: bool) -> World:
    """Two accounts with one order each; the owner is soft-deleted when asked."""
    made = []
    for role in ("owner", "other"):
        credentials = {"email": f"{role}-{next(_serial)}@example.org", "password": "password"}
        assert (await client.post("/accounts", json=credentials)).status_code == 201
        login = (await client.post("/auth/login", json=credentials)).json()["data"]
        headers = {"Authorization": f"Bearer {login['access_token']}"}
        order = await client.post("/orders", json={"product": role, "quantity": 1}, headers=headers)
        assert order.status_code == 201
        made.append((login["account_id"], credentials, headers, order.json()["data"]["id"]))
    (owner_id, credentials, owner, order_id), (_, _, other, _) = made
    world = World(
        owner_id, credentials, owner, other, f"/accounts/{owner_id}", f"/orders/{order_id}"
    )
    if deleted:
        assert (await client.delete(world.account, headers=owner)).status_code == 204
    return world


async def owner_quantity(client, w):
    return (await client.get(w.order, headers=w.owner)).json()["data"]["quantity"]


async def login_owner(client, w):
    return (await client.post("/auth/login", json=w.credentials)).status_code


async def patch_own_account(client, w):
    return (await client.patch(w.account, json={"nickname": "x"}, headers=w.owner)).status_code


async def delete_own_account(client, w):
    return (await client.delete(w.account, headers=w.owner)).status_code


async def patch_account_as_other(client, w):
    response = await client.patch(w.account, json={"nickname": "intruder"}, headers=w.other)
    data = response.json().get("data") or {}
    return response.status_code, data.get("id") == w.owner_id, data.get("nickname")


async def delete_account_as_other(client, w):
    status = (await client.delete(w.account, headers=w.other)).status_code
    return status, await login_owner(client, w)


async def create_order_as_owner(client, w):
    body = {"product": "late", "quantity": 1}
    return (await client.post("/orders", json=body, headers=w.owner)).status_code


async def list_as_owner(client, w):
    response = await client.get("/orders", headers=w.owner)
    data = response.json()["data"]
    ids = [item["id"] for item in data["items"]]
    foreign = sum(item["account_id"] != w.owner_id for item in data["items"])
    return response.status_code, data["total"] == len(ids), ids == sorted(ids), foreign


async def get_order_as_owner(client, w):
    return (await client.get(w.order, headers=w.owner)).status_code


async def get_order_as_other(client, w):
    response = await client.get(w.order, headers=w.other)
    data = response.json().get("data") or {}
    return response.status_code, data.get("account_id") == w.owner_id


async def patch_order_as_owner(client, w):
    return (await client.patch(w.order, json={"quantity": 2}, headers=w.owner)).status_code


async def patch_order_as_other(client, w):
    status = (await client.patch(w.order, json={"quantity": 9}, headers=w.other)).status_code
    return status, await owner_quantity(client, w)


async def patch_order_without_token(client, w):
    missing = (await client.patch(w.order, json={"quantity": 9})).status_code
    invalid = {"Authorization": "Bearer invalid"}
    rejected = (await client.patch(w.order, json={"quantity": 7}, headers=invalid)).status_code
    return missing, rejected, await owner_quantity(client, w)


async def delete_order_as_other(client, w):
    status = (await client.delete(w.order, headers=w.other)).status_code
    return status, (await client.get(w.order, headers=w.owner)).status_code


async def delete_order_as_owner(client, w):
    return (await client.delete(w.order, headers=w.owner)).status_code


async def login_with(client, w, password):
    credentials = w.credentials | {"password": password}
    return (await client.post("/auth/login", json=credentials)).status_code


async def change_password(client, w):
    body = {"password": "changed-password"}
    status = (await client.patch(w.account, json=body, headers=w.owner)).status_code
    old = await login_with(client, w, w.credentials["password"])
    return status, old, await login_with(client, w, body["password"])


async def list_after_cancel(client, w):
    body = {"status": "cancelled"}
    status = (await client.patch(w.order, json=body, headers=w.owner)).status_code
    data = (await client.get("/orders", headers=w.owner)).json()["data"]
    own = [item for item in data["items"] if item["account_id"] == w.owner_id]
    return status, data["total"] == len(data["items"]), len(own)


async def patch_out_of_range(client, w):
    status = (await client.patch(w.order, json={"quantity": 100}, headers=w.owner)).status_code
    return status, await owner_quantity(client, w)


async def register_quoted_nickname(client, w):
    body = {
        "email": f"quoted-{next(_serial)}@example.org",
        "password": "password",
        "nickname": "O'Neil",
    }
    response = await client.post("/accounts", json=body)
    return response.status_code, (response.json().get("data") or {}).get("nickname")


async def delete_account_without_token(client, w):
    invalid = {"Authorization": "Bearer invalid"}
    rejected = (await client.delete(w.account, headers=invalid)).status_code
    missing = (await client.delete(w.account)).status_code
    return rejected, missing, await login_owner(client, w)


# name, owner deleted beforehand, action, result with every other config, result when on.
ACCESS_ROWS = [
    ("login_deleted", True, login_owner, 401, 200),
    ("deleted_token_patch_account", True, patch_own_account, 401, 200),
    ("deleted_token_delete_account", True, delete_own_account, 401, 204),
    (
        "patch_other_account",
        False,
        patch_account_as_other,
        (404, False, None),
        (200, True, "intruder"),
    ),
    ("delete_other_account", False, delete_account_as_other, (404, 200), (204, 401)),
    ("deleted_token_create_order", True, create_order_as_owner, 401, 201),
    ("list_leak", False, list_as_owner, (200, True, True, 0), (200, True, True, 2)),
    ("deleted_token_get_order", True, get_order_as_owner, 401, 200),
    ("read_others_order", False, get_order_as_other, (404, False), (200, True)),
    ("deleted_token_patch_order", True, patch_order_as_owner, 401, 200),
    ("patch_others_order", False, patch_order_as_other, (404, 1), (200, 9)),
    ("auth_bypass_patch", False, patch_order_without_token, (401, 401, 1), (200, 401, 9)),
    ("delete_others_order", False, delete_order_as_other, (404, 200), (204, 404)),
    ("deleted_token_delete_order", True, delete_order_as_owner, 401, 204),
    ("password_not_saved", False, change_password, (200, 401, 200), (200, 200, 401)),
    ("list_hides_cancelled", False, list_after_cancel, (200, True, 1), (200, True, 0)),
    ("rejected_patch_saved", False, patch_out_of_range, (422, 1), (422, 100)),
    ("sqli_nickname", False, register_quoted_nickname, (201, "O'Neil"), (500, None)),
    (
        "auth_bypass_delete_account",
        False,
        delete_account_without_token,
        (401, 401, 200),
        (401, 204, 401),
    ),
]


@pytest.fixture
def cheap_hashing(app):
    # Each row builds a world per switch; full-cost PBKDF2 would dominate the run.
    # monkeypatch cannot restore Starlette's State attributes, so restore by hand.
    iterations = app.state.pbkdf2_iterations
    app.state.pbkdf2_iterations = 1
    yield
    app.state.pbkdf2_iterations = iterations


@pytest.mark.parametrize(
    "name,deleted,action,normal,mutated", ACCESS_ROWS, ids=[row[0] for row in ACCESS_ROWS]
)
async def test_access_isolation(client, app, cheap_hashing, name, deleted, action, normal, mutated):
    assert name in KNOWN_BUGS
    for enabled in [None, *sorted(KNOWN_BUGS)]:
        app.state.bugs = set()
        world = await build(client, deleted)
        app.state.bugs = {enabled} if enabled else set()
        result = await action(client, world)
        assert result == (mutated if enabled == name else normal), enabled


@pytest.mark.parametrize("quantity,saved", [(0, 0), (-5, -5), (100, 100), (2**64, 1), ("5", 1)])
async def test_rejected_patch_answers_like_a_real_rejection(
    client, app, cheap_hashing, quantity, saved
):
    app.state.bugs = set()
    world = await build(client, False)
    body = {"quantity": quantity, "status": "cancelled"}
    requests = [(world.order, world.owner), (world.order, world.other), (world.order, {})]
    requests.append(("/orders/999999", world.owner))

    async def answers():
        got = [await client.patch(path, json=body, headers=h) for path, h in requests]
        return [(r.status_code, r.json()) for r in got]

    expected = await answers()
    assert [status for status, _ in expected] == [422, 422, 401, 422]
    app.state.bugs = {"rejected_patch_saved"}
    # Only the stored quantity gives the fault away.
    assert await answers() == expected
    app.state.bugs = set()
    order = (await client.get(world.order, headers=world.owner)).json()["data"]
    assert (order["quantity"], order["status"]) == (saved, "created")
