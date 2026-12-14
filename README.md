# BankAccess

BankAccess is a local FastAPI demonstration with fictional retail accounts.
It is unsuitable for production. Use only generated demo credentials and
keep the server on localhost. Never enter customer data or real credentials.

## Setup

Use Python 3.14.11 on macOS or Linux with OpenSSL scrypt support. From the
repository root, create the environment if needed, then activate it.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

For a new checkout, run the generator once. Skip this step if
`credentials.local.json` already exists.

```sh
python -m scripts.generate_credentials
```

The generator creates a Git-ignored JSON file readable and writable only
by its owner (mode 0600). It contains plaintext demo passwords keyed by
username. Keep it private. The generator refuses to overwrite it.
To rotate all passwords, stop the server, remove the old file securely,
generate a new one and restart. Startup fails if the file is missing,
malformed, incomplete, has duplicate entries or allows group or other access.
Use the generator to replace invalid files.

Run one worker with access logging disabled to avoid recording request URLs.

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

## Try the API

The [interactive docs](http://127.0.0.1:8000/docs) show the API schema.
In a second terminal with the virtual environment activated, check public health.

```sh
curl -i http://127.0.0.1:8000/health
```

The following example reads the password locally, posts JSON to
`/login`, and sends the returned token in the Authorization header.
It prints only account data and status codes. Change the username to try
another role. Keep passwords and tokens out of URLs and logs.

```sh
python - <<'PY'
import json
from pathlib import Path

import httpx

username = "customer1"
passwords = json.loads(Path("credentials.local.json").read_text())
with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False) as client:
    login = client.post("/login", json={"username": username, "password": passwords[username]})
    login.raise_for_status()
    token = login.json()["access_token"]
    for path in ("/accounts", "/accounts/ACC001", "/accounts/ACC003", "/accounts/ACC999"):
        response = client.get(path, headers={"Authorization": f"Bearer {token}"})
        print(path, response.status_code, response.json())
PY
```

## Permissions

| Username | Role | Access rule | Visible accounts |
|---|---|---|---|
| customer1 | Customer | Owns USR001 accounts | ACC001, ACC002 |
| customer2 | Customer | Owns USR002 accounts | ACC003 |
| banker1 | Banker | Assigned to USR001 only | ACC001, ACC002 |
| admin1 | Administrator | All accounts | ACC001, ACC002, ACC003 |

Both account routes resolve roles and assignments on the server for every
request. The collection returns an empty list when no accounts qualify.
Individual records include account ID, owner ID, account type and a USD
balance serialized as a decimal string to preserve cents.

- `GET /health` returns 200 and `{"status":"ok"}` without a token.
- `POST /login` returns an access token, bearer token type and a lifetime
  of 900 seconds. Invalid credentials return 401. Invalid request bodies
  return 422 without echoing the submitted fields.
- Both account routes return 401 for missing, invalid or expired tokens.
  Unsupported roles receive 403.
- `GET /accounts/{account_id}` returns the same 404 for an inaccessible
  account and an unknown ID.

## Security boundaries

The server derives salted scrypt hashes at startup (N=131072, r=8, p=1).
Allow roughly 128 MiB of working memory per hash plus process overhead.
The OpenSSL limit is 256 MiB per operation. Hashing runs serially to bound
memory use, so concurrent logins can queue.

The server stores only SHA-256 digests of opaque random tokens with user IDs
and absolute expiration times. Activity never extends the 15-minute lifetime.
Restarting invalidates all sessions. Workers cannot share sessions.
Expired sessions are removed during session operations.

Anyone holding a valid token can reuse it until expiry. There is no logout,
refresh, MFA, rate limiting, session count limit or persistent audit trail.
Local HTTP provides no transport encryption. This demo lacks the operational
and security controls required for deployment.

## Tests and coverage

Tests use temporary, independently generated credentials and run without a
server or local credentials file. From the activated environment run

```sh
python -m pytest -v --cov=app --cov-report=term-missing --cov-report=xml:coverage.xml
```

Git ignores the generated XML report, coverage data and test caches.
