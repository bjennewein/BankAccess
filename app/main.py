from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .auth import CREDENTIALS, Auth, current_user, load_passwords
from .authorization import can_access_account
from .data import ACCOUNTS
from .models import Account, LoginRequest, TokenResponse, User


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.auth = Auth(load_passwords(CREDENTIALS))
    try:
        yield
    finally:
        del app.state.auth


app = FastAPI(
    title="BankAccess",
    description="Local demo with fictional accounts. Unsuitable for production.",
    lifespan=lifespan,
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request: Request, exc: RequestValidationError):
    # FastAPI's default validation errors can echo submitted credentials.
    return JSONResponse({"detail": "Invalid request"}, status_code=422)


@app.post("/login")
def login(credentials: LoginRequest, request: Request, response: Response) -> TokenResponse:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return request.app.state.auth.login(credentials)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/accounts")
def list_accounts(response: Response, user: User = Depends(current_user)) -> list[Account]:
    response.headers["Cache-Control"] = "no-store"
    return [account for account in ACCOUNTS.values() if can_access_account(user, account)]


@app.get("/accounts/{account_id}")
def get_account(account_id: str, response: Response, user: User = Depends(current_user)) -> Account:
    account = ACCOUNTS.get(account_id)
    if account is None or not can_access_account(user, account):
        raise HTTPException(404, "Account not found")
    response.headers["Cache-Control"] = "no-store"
    return account
