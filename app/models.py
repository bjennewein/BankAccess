from decimal import Decimal

from pydantic import BaseModel


class Account(BaseModel):
    account_id: str
    owner_id: str
    account_type: str
    balance: Decimal
