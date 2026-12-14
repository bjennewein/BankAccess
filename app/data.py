"""Fictional accounts for local development only."""

from decimal import Decimal

from .models import Account, Role, User

ACCOUNTS = {
    account.account_id: account
    for account in (
        Account(
            account_id="ACC001",
            owner_id="USR001",
            account_type="checking",
            balance=Decimal("1250.00"),
        ),
        Account(
            account_id="ACC002",
            owner_id="USR001",
            account_type="savings",
            balance=Decimal("5000.00"),
        ),
        Account(
            account_id="ACC003",
            owner_id="USR002",
            account_type="checking",
            balance=Decimal("875.50"),
        ),
    )
}

USERS = {
    user.user_id: user
    for user in (
        User("USR001", "customer1", Role.CUSTOMER),
        User("USR002", "customer2", Role.CUSTOMER),
        User("BNK001", "banker1", Role.BANKER, frozenset({"USR001"})),
        User("ADM001", "admin1", Role.ADMINISTRATOR),
    )
}
