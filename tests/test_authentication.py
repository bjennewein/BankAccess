import asyncio
import hashlib
import json
import secrets

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import main
from app.auth import PasswordRecord, load_passwords
from app.data import USERS
from scripts.generate_credentials import generate


@pytest.mark.parametrize("exception_type", [RuntimeError, asyncio.CancelledError])
def test_lifespan_cleans_up_on_exception(monkeypatch, exception_type):
    app = FastAPI()
    monkeypatch.setattr(main, "load_passwords", lambda _: {})

    async def exercise_lifespan():
        with pytest.raises(exception_type):
            async with main.lifespan(app):
                assert hasattr(app.state, "auth")
                raise exception_type()

        assert not hasattr(app.state, "auth")

    asyncio.run(exercise_lifespan())


def test_password_storage():
    value = secrets.token_urlsafe(32)
    first, second = PasswordRecord.create(value), PasswordRecord.create(value)
    assert first.salt != second.salt and first.digest != second.digest
    assert first.matches(value)
    assert not first.matches(secrets.token_urlsafe(32))


def test_login(client, credentials, headers):
    name = "customer1"
    response = client.post("/login", json={"username": name, "password": credentials[0][name]})
    token = response.json()["access_token"]
    assert headers[name]["Authorization"] != "Bearer " + token
    assert hashlib.sha256(token.encode()).digest() in client.app.state.auth.sessions
    assert set(response.json()) == {"access_token", "expires_in", "token_type"}


def test_bad_credentials(client, credentials):
    for name in ("customer1", "unknown"):
        response = client.post("/login", json={"username": name, "password": credentials[0]["admin1"]})
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid credentials"}


def test_invalid_input_is_redacted(client, credentials):
    valid = {"username": "customer1", "password": credentials[0]["customer1"]}
    for data in ({}, {"username": "a"}, {"password": valid["password"]},
                 dict(valid, username=""), dict(valid, password=""),
                 dict(valid, role="administrator"), dict(valid, password="x" * 257)):
        response = client.post("/login", json=data)
        assert response.status_code == 422
        assert response.json() == {"detail": "Invalid request"}


@pytest.mark.parametrize("path", ["/accounts", "/accounts/ACC001", "/accounts/unknown"])
def test_invalid_authentication(client, headers, path):
    valid = headers["customer1"]["Authorization"]
    changed = valid[:-1] + ("B" if valid[-1] == "A" else "A")
    for value in (None, "Basic abc", "Bearer ", "Bearer admin", changed,
                  "Bearer " + secrets.token_urlsafe(32)):
        response = client.get(path, headers={"Authorization": value} if value else {})
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    duplicate = [("Authorization", valid), ("Authorization", headers["admin1"]["Authorization"])]
    assert client.get(path, headers=duplicate).status_code == 401


@pytest.mark.parametrize("elapsed", [900, 901])
def test_absolute_expiry(client, headers, elapsed):
    auth = client.app.state.auth
    auth.clock = lambda: 899
    assert client.get("/accounts", headers=headers["customer1"]).status_code == 200
    auth.clock = lambda: elapsed
    for path in ("/accounts", "/accounts/ACC001"):
        assert client.get(path, headers=headers["customer1"]).status_code == 401
    assert not auth.sessions


def test_removed_user(client, headers, monkeypatch):
    monkeypatch.delitem(USERS, "USR001")
    assert client.get("/accounts", headers=headers["customer1"]).status_code == 401


def test_invalid_config(tmp_path, monkeypatch):
    path = tmp_path / "credentials.json"
    monkeypatch.setattr(main, "CREDENTIALS", path)
    secret = secrets.token_urlsafe(32)
    for content in (None, "{", "[]", json.dumps({"admin1": secret}),
                    json.dumps({u.username: secret for u in USERS.values()}),
                    '{"admin1":1,"admin1":2}'):
        if content is not None:
            path.write_text(content)
            path.chmod(0o600)
        with pytest.raises(RuntimeError, match="^Missing or invalid demo credentials. See README.$"):
            with TestClient(main.app):
                pytest.fail("Invalid configuration accepted")


def test_generated_config(tmp_path, monkeypatch):
    path = tmp_path / "credentials.json"
    generate(path)
    with pytest.raises(FileExistsError):
        generate(path)
    assert path.stat().st_mode & 0o077 == 0
    monkeypatch.setattr(main, "CREDENTIALS", path)
    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
    path.chmod(0o644)
    with pytest.raises(RuntimeError):
        load_passwords(path)


def test_missing_password_record(client, credentials, monkeypatch):
    passwords = client.app.state.auth.passwords
    monkeypatch.delitem(passwords, "admin1")
    data = {"username": "admin1", "password": credentials[0][next(iter(passwords))]}
    assert client.post("/login", json=data).status_code == 401
