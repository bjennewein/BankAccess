from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class Account(BaseModel):
    account_id: str
    owner_id: str
    account_type: str
    balance: Decimal


class Role(StrEnum):
    CUSTOMER = "customer"
    BANKER = "banker"
    ADMINISTRATOR = "administrator"


@dataclass(frozen=True)
class User:
    user_id: str
    username: str
    role: Role
    assigned_customer_ids: frozenset[str] = frozenset()


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=64)
    password: SecretStr = Field(min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900
