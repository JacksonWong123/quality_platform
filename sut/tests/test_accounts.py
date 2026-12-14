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
