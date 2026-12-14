import hashlib

import pytest
from sqlalchemy import select

from sut.models import AuthToken


async def test_login_and_token_storage(app, client, register, login):
    account = await register()
    tokens = []
    for _ in range(2):
        response = await login(email=account["email"].upper())
        assert response.status_code == 200
        data = response.json()["data"]
        assert set(data) == {"access_token", "token_type", "account_id"}
        assert data["token_type"] == "bearer"
        assert data["account_id"] == account["id"]
        tokens.append(data["access_token"])
    assert tokens[0] != tokens[1]
    async with app.state.sessions() as session:
        stored = set(await session.scalars(select(AuthToken.token_hash)))
    assert stored == {hashlib.sha256(token.encode()).hexdigest() for token in tokens}


@pytest.mark.parametrize("changes", [{"password": "wrong-pass"}, {"email": "absent@example.org"}])
async def test_invalid_credentials(register, login, changes):
    await register()
    response = await login(**changes)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"


async def test_login_rejects_extra_fields(client):
    response = await client.post(
        "/auth/login",
        json={
            "email": "a@example.org",
            "password": "password",
            "extra": "field",
        },
    )
    assert response.status_code == 422
