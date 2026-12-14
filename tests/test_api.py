def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_accounts(client, headers):
    response = client.get("/accounts", headers=headers["admin1"])
    assert response.status_code == 200
    accounts = response.json()
    assert len(accounts) == 3
    assert {a["account_id"]: a["owner_id"] for a in accounts} == {
        "ACC001": "USR001",
        "ACC002": "USR001",
        "ACC003": "USR002",
    }


def test_account_fields_and_balances(client, headers):
    accounts = client.get("/accounts", headers=headers["admin1"]).json()
    for account in accounts:
        assert set(account) == {"account_id", "owner_id", "account_type", "balance"}
    assert {a["account_id"]: (a["account_type"], a["balance"]) for a in accounts} == {
        "ACC001": ("checking", "1250.00"),
        "ACC002": ("savings", "5000.00"),
        "ACC003": ("checking", "875.50"),
    }


def test_get_account(client, headers):
    response = client.get("/accounts/ACC003", headers=headers["admin1"])
    assert response.status_code == 200
    assert response.json() == {
        "account_id": "ACC003",
        "owner_id": "USR002",
        "account_type": "checking",
        "balance": "875.50",
    }


def test_missing_account(client, headers):
    response = client.get("/accounts/ACC999", headers=headers["admin1"])
    assert response.status_code == 404
    assert response.json() == {"detail": "Account not found"}


def test_unsupported_method(client):
    assert client.post("/accounts").status_code == 405


def test_unknown_route(client):
    assert client.get("/unknown").status_code == 404
