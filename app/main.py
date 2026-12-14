from fastapi import FastAPI, HTTPException

from .data import ACCOUNTS
from .models import Account

app = FastAPI(
    title="BankAccess",
    description="Unauthenticated local demo with fictional accounts. Unsuitable for production.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/accounts")
def list_accounts() -> list[Account]:
    return list(ACCOUNTS.values())


@app.get("/accounts/{account_id}")
def get_account(account_id: str) -> Account:
    account = ACCOUNTS.get(account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account
