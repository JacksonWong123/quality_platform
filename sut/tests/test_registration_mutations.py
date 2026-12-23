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


async def test_duplicate_email_and_quotes(client, app, account_with_token):
    account, headers = await account_with_token()
    body = {"email": account["email"], "password": "password"}
    app.state.bugs = {"dup_email"}
    assert (await client.post("/accounts", json=body)).json()["data"]["id"] == account["id"]
    assert (
        await client.post("/accounts", json=body | {"password": "incorrect"})
    ).status_code == 409
    app.state.bugs = {"sqli_product", "sqli_email"}
    product = {"product": "reader's copy", "quantity": 1}
    email = body | {"email": "o'brien@example.org"}
    for path, data in [("/orders", product), ("/accounts", email)]:
        response = await client.post(path, headers=headers, json=data)
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "internal_error"
    app.state.bugs.clear()
    assert (await client.post("/accounts", json=email)).status_code == 201
    assert (await client.post("/orders", json=product, headers=headers)).status_code == 201


async def test_concurrent_registrations_survive_the_reregister_switch(client, app):
    import asyncio

    async def signup(n):
        body = {"email": f"parallel-{n}@example.org", "password": "password"}
        return (await client.post("/accounts", json=body)).status_code

    iterations, app.state.pbkdf2_iterations = app.state.pbkdf2_iterations, 1
    app.state.bugs = {"reregister_deleted_email"}
    try:
        # Locking the gap of an email nobody deleted made parallel sign-ups deadlock.
        for batch in range(5):
            statuses = await asyncio.gather(*(signup(batch * 10 + n) for n in range(10)))
            assert statuses == [201] * 10
    finally:
        app.state.pbkdf2_iterations = iterations
