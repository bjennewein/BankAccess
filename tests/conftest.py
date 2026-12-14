import json

import pytest
from fastapi.testclient import TestClient

from app.auth import Auth, load_passwords
from app.main import app
from scripts.generate_credentials import generate


@pytest.fixture(scope="session")
def credentials(tmp_path_factory):
    path = tmp_path_factory.mktemp("demo") / "credentials.json"
    generate(path)
    try:
        return json.loads(path.read_text()), load_passwords(path)
    finally:
        path.unlink()


@pytest.fixture(scope="session")
def logins(credentials):
    # Exercise the actual login endpoint once per identity. Copy its sessions
    # into a fresh store per test so the expensive hashes need not be repeated.
    values, passwords = credentials
    auth = Auth(passwords, clock=lambda: 0)
    app.state.auth = auth
    client = TestClient(app)
    headers = {}
    for name, password in values.items():
        result = client.post("/login", json={"username": name, "password": password})
        assert result.status_code == 200
        assert result.headers["cache-control"] == "no-store"
        body = result.json()
        assert body["expires_in"] == 900 and body["token_type"] == "bearer"
        headers[name] = {"Authorization": "Bearer " + body["access_token"]}
    del app.state.auth
    return headers, auth.sessions


@pytest.fixture
def headers(logins):
    return {name: dict(header) for name, header in logins[0].items()}


@pytest.fixture
def client(credentials, logins):
    auth = Auth(credentials[1], clock=lambda: 0)
    auth.sessions = logins[1].copy()
    app.state.auth = auth
    try:
        yield TestClient(app)
    finally:
        del app.state.auth
