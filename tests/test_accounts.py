def test_create_account_and_read_balance(client):
    response = client.post("/accounts", json={"owner_name": "Ari"})

    assert response.status_code == 201
    account = response.json()
    assert account["owner_name"] == "Ari"
    assert account["balance_paise"] == 0

    balance = client.get(f"/accounts/{account['id']}/balance")
    assert balance.status_code == 200
    assert balance.json() == {
        "account_id": account["id"],
        "balance_paise": 0,
    }


def test_list_accounts(client):
    created = client.post("/accounts", json={"owner_name": "Ari"}).json()

    response = client.get("/accounts")

    assert response.status_code == 200
    assert response.json() == [created]


def test_duplicate_owner_name_is_rejected_case_insensitively(client):
    first = client.post("/accounts", json={"owner_name": "  Alex Smith "})
    duplicate = client.post("/accounts", json={"owner_name": "alex smith"})

    assert first.status_code == 201
    assert first.json()["owner_name"] == "Alex Smith"
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == (
        "An account with this owner name already exists."
    )


def test_blank_owner_name_is_rejected(client):
    response = client.post("/accounts", json={"owner_name": "   "})

    assert response.status_code == 422


def test_deposit_increases_balance(client):
    account = client.post("/accounts", json={}).json()

    response = client.post(
        f"/accounts/{account['id']}/deposit",
        json={"amount_paise": 1250},
    )

    assert response.status_code == 200
    assert response.json() == {
        "account_id": account["id"],
        "amount_paise": 1250,
        "balance_paise": 1250,
    }


def test_deposit_is_idempotent(client):
    account = client.post("/accounts", json={}).json()
    path = f"/accounts/{account['id']}/deposit"

    first = client.post(
        path,
        json={"amount_paise": 500},
        headers={"Idempotency-Key": "deposit-once"},
    )
    duplicate = client.post(
        path,
        json={"amount_paise": 500},
        headers={"Idempotency-Key": "deposit-once"},
    )

    assert first.status_code == duplicate.status_code == 200
    assert first.json() == duplicate.json()
    assert client.get(f"/accounts/{account['id']}/balance").json()[
        "balance_paise"
    ] == 500


def test_unknown_account_returns_not_found(client):
    response = client.get("/accounts/missing/balance")

    assert response.status_code == 404
