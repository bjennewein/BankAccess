import hashlib
import hmac
import json
import os
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .data import USERS
from .models import LoginRequest, Role, TokenResponse, User

CREDENTIALS = Path(__file__).resolve().parents[1] / "credentials.local.json"
bearer = HTTPBearer(auto_error=False)
# Limit concurrent memory use to one scrypt operation per process.
_hash_lock = Lock()


def derive(password: str, salt: bytes) -> bytes:
    with _hash_lock:
        return hashlib.scrypt(
            password.encode(), salt=salt, n=2**17, r=8, p=1,
            maxmem=256 * 1024**2, dklen=32,
        )


@dataclass(frozen=True)
class PasswordRecord:
    salt: bytes
    digest: bytes

    @classmethod
    def create(cls, password: str):
        salt = secrets.token_bytes(16)
        return cls(salt, derive(password, salt))

    def matches(self, password: str) -> bool:
        return hmac.compare_digest(self.digest, derive(password, self.salt))


def unique_keys(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError
    return values


def load_passwords(path: Path) -> dict[str, PasswordRecord]:
    try:
        with path.open("rb") as file:
            info = os.fstat(file.fileno())
            if path.is_symlink() or info.st_mode & 0o077 or info.st_size > 4096:
                raise ValueError
            values = json.loads(file.read(4097).decode(), object_pairs_hook=unique_keys)
        if not isinstance(values, dict) or set(values) != {u.username for u in USERS.values()}:
            raise ValueError
        if not all(isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]{43}", v)
                   for v in values.values()) or len(set(values.values())) != len(values):
            raise ValueError
    except (OSError, ValueError, RecursionError):
        raise RuntimeError("Missing or invalid demo credentials. See README.") from None
    return {name: PasswordRecord.create(value) for name, value in values.items()}


@dataclass(frozen=True)
class Session:
    user_id: str
    expires_at: float


class Auth:
    def __init__(self, passwords, clock=time.monotonic):
        self.passwords = passwords
        self.clock = clock
        self.sessions: dict[bytes, Session] = {}
        self.lock = Lock()

    def prune(self, now: float):
        for key in [k for k, s in self.sessions.items() if s.expires_at <= now]:
            del self.sessions[key]

    def login(self, credentials: LoginRequest) -> TokenResponse:
        user = next((u for u in USERS.values() if u.username == credentials.username), None)
        # Always perform one real hash, even for an unknown name.
        record = self.passwords.get(credentials.username)
        verifier = record or next(iter(self.passwords.values()))
        valid = verifier.matches(credentials.password.get_secret_value())
        if not valid or record is None or user is None:
            raise HTTPException(401, "Invalid credentials")
        result = TokenResponse(access_token=secrets.token_urlsafe(32))
        key = hashlib.sha256(result.access_token.encode()).digest()
        with self.lock:
            now = self.clock()
            self.prune(now)
            self.sessions[key] = Session(user.user_id, now + result.expires_in)
        return result

    def resolve(self, token: str) -> User:
        key = hashlib.sha256(token.encode()).digest()
        with self.lock:
            self.prune(self.clock())
            session = self.sessions.get(key)
        user = USERS.get(session.user_id) if session else None
        if user is None:
            raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})
        if not isinstance(user.role, Role):
            raise HTTPException(403, "Access denied")
        return user


def current_user(request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    if (len(request.headers.getlist("authorization")) != 1 or not credentials
            or not re.fullmatch(r"[A-Za-z0-9_-]{43}", credentials.credentials)):
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return request.app.state.auth.resolve(credentials.credentials)
