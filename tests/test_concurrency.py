from concurrent.futures import ThreadPoolExecutor


def test_concurrent_transfers_cannot_double_spend(client):
    source_id = client.post("/accounts", json={}).json()["id"]
    destination_id = client.post("/accounts", json={}).json()["id"]
    client.post(
        f"/accounts/{source_id}/deposit",
        json={"amount_paise": 500},
    )
    payload = {
        "source_account_id": source_id,
        "destination_account_id": destination_id,
        "amount_paise": 100,
    }

    def submit_transfer(index):
        return client.post(
            "/transfers",
            json=payload,
            headers={"Idempotency-Key": f"concurrent-{index}"},
        )

    with ThreadPoolExecutor(max_workers=10) as executor:
        responses = list(executor.map(submit_transfer, range(10)))

    assert sum(response.status_code == 201 for response in responses) == 5
    assert sum(response.status_code == 409 for response in responses) == 5
    assert client.get(f"/accounts/{source_id}/balance").json()[
        "balance_paise"
    ] == 0
    assert client.get(f"/accounts/{destination_id}/balance").json()[
        "balance_paise"
    ] == 500
