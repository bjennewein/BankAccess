from dataclasses import replace

import pytest

from app.data import USERS
from app.models import Role


@pytest.mark.parametrize("name,allowed", [
    ("customer1", {"ACC001", "ACC002"}),
    ("customer2", {"ACC003"}),
    ("banker1", {"ACC001", "ACC002"}),
    ("admin1", {"ACC001", "ACC002", "ACC003"}),
])
def test_access_matrix(client, headers, name, allowed):
    auth = headers[name]
    result = client.get("/accounts", headers=auth)
    assert result.status_code == 200
    assert {a["account_id"] for a in result.json()} == allowed
    missing = client.get("/accounts/unknown", headers=auth)
    assert missing.status_code == 404
    for account_id in ("ACC001", "ACC002", "ACC003"):
        response = client.get("/accounts/" + account_id, headers=auth)
        if account_id in allowed:
            assert response.status_code == 200
            assert response.json() in result.json()
        else:
            assert response.status_code == 404
            assert response.content == missing.content


def test_untrusted_identity(client, headers):
    auth = {**headers["customer1"], "X-Role": "administrator", "X-User-ID": "ADM001"}
    params = {"role": "administrator", "owner_id": "USR002", "user_id": "ADM001"}
    result = client.get("/accounts", headers=auth, params=params)
    assert {a["account_id"] for a in result.json()} == {"ACC001", "ACC002"}
    assert client.get("/accounts/ACC003", headers=auth, params=params).status_code == 404


def test_assignments(client, headers, monkeypatch):
    for ids, count in [((), 0), (("USR001", "USR002"), 3)]:
        banker = replace(USERS["BNK001"], assigned_customer_ids=frozenset(ids))
        monkeypatch.setitem(USERS, "BNK001", banker)
        response = client.get("/accounts", headers=headers["banker1"])
        assert response.status_code == 200
        assert len(response.json()) == count


def test_current_role(client, headers, monkeypatch):
    auth = headers["admin1"]
    for role, status in [(Role.BANKER, 404), ("unknown", 403)]:
        monkeypatch.setitem(USERS, "ADM001", replace(USERS["ADM001"], role=role))
        assert client.get("/accounts/ACC001", headers=auth).status_code == status
    assert client.get("/accounts", headers=auth).status_code == 403
