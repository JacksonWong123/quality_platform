from datetime import UTC, datetime

import pytest


async def test_register(client):
    response = await client.post(
        "/accounts", json={"email": "User@Example.org", "password": "password", "nickname": "甲"}
    )
    assert response.status_code == 201
    account = response.json()["data"]
    assert set(account) == {"id", "email", "nickname", "created_at", "updated_at"}
    assert account["id"] > 0
    assert account["email"] == "user@example.org"
    assert account["nickname"] == "甲"
    for field in ("created_at", "updated_at"):
        assert datetime.fromisoformat(account[field]).tzinfo == UTC


async def test_duplicate(client):
    data = {"email": "a@example.org", "password": "password"}
    first = await client.post("/accounts", json=data)
    assert first.json()["data"]["nickname"] is None
    for email in (data["email"], data["email"].upper()):
        duplicate = await client.post("/accounts", json={**data, "email": email})
        assert duplicate.status_code == 409
        assert duplicate.json()["error"]["code"] == "email_taken"


@pytest.mark.parametrize(
    "changes",
    [
        {"email": "invalid"},
        {"password": "a" * 7},
        {"password": "a" * 65},
        {"nickname": ""},
        {"nickname": "x" * 33},
        {"extra": True},
    ],
)
async def test_invalid_registration(client, changes):
    response = await client.post(
        "/accounts",
        json={
            "email": "user@example.org",
            "password": "password",
            **changes,
        },
    )
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


async def test_update_account(client, account_with_token, login):
    account, headers = await account_with_token()
    path = f"/accounts/{account['id']}"
    changed = await client.patch(
        path, headers=headers, json={"nickname": "new", "password": "replacement"}
    )
    assert changed.status_code == 200
    assert changed.json()["data"]["nickname"] == "new"
    assert (await login()).status_code == 401
    assert (await login(password="replacement")).status_code == 200
    cleared = await client.patch(path, headers=headers, json={"nickname": None})
    assert cleared.json()["data"]["nickname"] is None


@pytest.mark.parametrize(
    "body", [{}, {"password": None}, {"password": "short"}, {"email": "new@example.org"}]
)
async def test_invalid_patch(client, account_with_token, body):
    account, headers = await account_with_token()
    assert (
        await client.patch(f"/accounts/{account['id']}", headers=headers, json=body)
    ).status_code == 422


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
async def test_account_access(client, account_with_token, method):
    account, _ = await account_with_token()
    _, other = await account_with_token("other@example.org")
    body = {"json": {"nickname": "new"}} if method == "PATCH" else {}
    for target in (account["id"], 999):
        response = await client.request(method, f"/accounts/{target}", headers=other, **body)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "account_not_found"


@pytest.mark.parametrize(
    ("value", "code"),
    [
        ("", "missing_token"),
        ("Basic abc", "missing_token"),
        ("Bearer", "missing_token"),
        ("Bearer a b", "missing_token"),
        ("Bearer unknown", "invalid_token"),
    ],
)
async def test_auth_header(client, value, code):
    headers = {"Authorization": value} if value else {}
    for method, body in (("DELETE", {}), ("PATCH", {"json": {"nickname": None}})):
        response = await client.request(method, "/accounts/1", headers=headers, **body)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == code
        assert response.headers["www-authenticate"] == "Bearer"


async def test_soft_delete(client, account_with_token, login):
    account, headers = await account_with_token()
    path = f"/accounts/{account['id']}"
    second_token = (await login()).json()["data"]["access_token"]
    second = {"Authorization": f"Bearer {second_token}"}
    for token in (headers, second):
        assert (await client.patch(path, headers=token, json={"nickname": "ok"})).status_code == 200
    deleted = await client.delete(path, headers=headers)
    assert deleted.status_code == 204
    assert deleted.content == b""
    for token in (headers, second):
        denied = await client.delete(path, headers=token)
        assert denied.status_code == 401
        assert denied.json()["error"]["code"] == "invalid_token"
    denied = await login()
    assert denied.status_code == 401
    assert denied.json()["error"]["code"] == "invalid_credentials"
    duplicate = await client.post(
        "/accounts", json={"email": account["email"], "password": "password"}
    )
    assert duplicate.status_code == 409
    _, other = await account_with_token("other@example.org")
    assert (await client.delete(path, headers=other)).status_code == 404


async def test_soft_delete_retains_token_record(app, client, account_with_token):
    from sqlalchemy import select

    from sut.models import AuthToken
    from sut.security import token_hash

    account, headers = await account_with_token()
    response = await client.delete(f"/accounts/{account['id']}", headers=headers)
    assert response.status_code == 204
    async with app.state.sessions() as session:
        token = await session.scalar(select(AuthToken).where(AuthToken.account_id == account["id"]))
        assert token.token_hash == token_hash(headers["Authorization"].removeprefix("Bearer "))
    denied = await client.get("/orders", headers=headers)
    assert denied.status_code == 401
    assert denied.json()["error"]["code"] == "invalid_token"
