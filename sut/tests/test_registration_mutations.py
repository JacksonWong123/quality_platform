import pytest


@pytest.mark.parametrize(
    "name,email,normal",
    [
        ("email_case_sensitive", "Alice@example.org", 409),
        ("email_unvalidated", "missing-at", 422),
        ("reregister_deleted_email", "alice@example.org", 409),
    ],
)
async def test_registration_mutations(client, app, account_with_token, name, email, normal):
    account, headers = await account_with_token()
    if name == "reregister_deleted_email":
        assert (
            await client.delete(f"/accounts/{account['id']}", headers=headers)
        ).status_code == 204
    body = {"email": email, "password": "password"}
    assert (await client.post("/accounts", json=body)).status_code == normal
    app.state.bugs.add(name)
    registered = await client.post("/accounts", json=body)
    assert registered.status_code == 201
    assert registered.json()["data"]["id"] != account["id"]
