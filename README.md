# BankAccess

BankAccess is a read-only FastAPI demo for a fictional retail bank.

> **Local development only.** This baseline has no authentication or
> authorization. Anyone who can reach the API can read every account.
> All data is fictional and stored in memory. Keep the server on localhost,
> never enter real customer data or credentials, and do not use it in production.

## Set up

Use Python 3.14.11. From the repository root on macOS or Linux, create a
virtual environment if needed and activate it.

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run locally

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the interactive API docs](http://127.0.0.1:8000/docs) or run these
requests from a second terminal. Stop the server with Ctrl+C.

```sh
curl -i http://127.0.0.1:8000/health
curl -i http://127.0.0.1:8000/accounts
curl -i http://127.0.0.1:8000/accounts/ACC001
curl -i http://127.0.0.1:8000/accounts/ACC999
```

The health check returns `{"status":"ok"}`. The collection contains three
accounts across two owners. An exact account ID returns one record.
Unknown IDs such as `ACC999` return HTTP 404 with `{"detail":"Account not found"}`.

Balances are USD amounts stored as Python decimals and returned as JSON
strings to preserve cents. The response for `ACC001` is

```json
{
  "account_id": "ACC001",
  "owner_id": "USR001",
  "account_type": "checking",
  "balance": "1250.00"
}
```

## Test and measure coverage

Run from the repository root with the virtual environment active.
The tests run in process and require no running server.

```sh
python -m pytest -v
```

To run the suite with both terminal and XML coverage reports, use

```sh
python -m pytest -v --cov=app --cov-report=term-missing --cov-report=xml:coverage.xml
```

This generates `coverage.xml` in the repository root for future SonarQube
Cloud integration. Git ignores the report, coverage data and test caches.
