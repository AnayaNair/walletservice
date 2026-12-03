def create_account(client):
    return client.post("/accounts", json={}).json()["id"]


def test_successful_transfer_updates_both_balances(client):
    source_id = create_account(client)
    destination_id = create_account(client)
    client.post(
        f"/accounts/{source_id}/deposit",
        json={"amount_paise": 1000},
    )

    response = client.post(
        "/transfers",
        json={
            "source_account_id": source_id,
            "destination_account_id": destination_id,
            "amount_paise": 350,
        },
    )

    assert response.status_code == 201
    transfer = response.json()
    assert transfer["source_account_id"] == source_id
    assert transfer["destination_account_id"] == destination_id
    assert transfer["amount_paise"] == 350
    assert client.get(f"/accounts/{source_id}/balance").json()[
        "balance_paise"
    ] == 650
    assert client.get(f"/accounts/{destination_id}/balance").json()[
        "balance_paise"
    ] == 350


def test_insufficient_balance_does_not_transfer(client):
    source_id = create_account(client)
    destination_id = create_account(client)
    client.post(
        f"/accounts/{source_id}/deposit",
        json={"amount_paise": 100},
    )

    response = client.post(
        "/transfers",
        json={
            "source_account_id": source_id,
            "destination_account_id": destination_id,
            "amount_paise": 101,
        },
    )

    assert response.status_code == 409
    assert client.get(f"/accounts/{source_id}/balance").json()[
        "balance_paise"
    ] == 100
    assert client.get(f"/accounts/{destination_id}/balance").json()[
        "balance_paise"
    ] == 0


def test_duplicate_transfer_request_is_idempotent(client):
    source_id = create_account(client)
    destination_id = create_account(client)
    client.post(
        f"/accounts/{source_id}/deposit",
        json={"amount_paise": 800},
    )
    payload = {
        "source_account_id": source_id,
        "destination_account_id": destination_id,
        "amount_paise": 300,
    }
    headers = {"Idempotency-Key": "transfer-once"}

    first = client.post("/transfers", json=payload, headers=headers)
    duplicate = client.post("/transfers", json=payload, headers=headers)

    assert first.status_code == duplicate.status_code == 201
    assert first.json() == duplicate.json()
    assert client.get(f"/accounts/{source_id}/balance").json()[
        "balance_paise"
    ] == 500
    assert client.get(f"/accounts/{destination_id}/balance").json()[
        "balance_paise"
    ] == 300


def test_reusing_idempotency_key_with_different_request_conflicts(client):
    source_id = create_account(client)
    destination_id = create_account(client)
    client.post(
        f"/accounts/{source_id}/deposit",
        json={"amount_paise": 800},
    )
    headers = {"Idempotency-Key": "same-key"}
    first_payload = {
        "source_account_id": source_id,
        "destination_account_id": destination_id,
        "amount_paise": 100,
    }
    second_payload = {**first_payload, "amount_paise": 200}

    assert client.post(
        "/transfers", json=first_payload, headers=headers
    ).status_code == 201
    response = client.post("/transfers", json=second_payload, headers=headers)

    assert response.status_code == 409


def test_transfer_to_same_account_is_rejected(client):
    account_id = create_account(client)

    response = client.post(
        "/transfers",
        json={
            "source_account_id": account_id,
            "destination_account_id": account_id,
            "amount_paise": 10,
        },
    )

    assert response.status_code == 400
