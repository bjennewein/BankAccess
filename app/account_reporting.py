"""Controlled quality gate experiment. Local reporting for synthetic USD accounts."""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .models import Account

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


@dataclass
class PortfolioSummary:
    account_count: int
    customer_count: int
    total: Decimal
    average: Decimal
    totals_by_type: dict[str, Decimal]
    totals_by_owner: dict[str, Decimal]
    counts_by_owner: dict[str, int]
    largest_account_id: str | None
    smallest_account_id: str | None
    balance_bands: dict[str, int]
    low_balance_ids: list[str]


def total_balance(accounts: Sequence[Account]) -> Decimal:
    return sum((account.balance for account in accounts), ZERO)


def average_balance(accounts: Sequence[Account]) -> Decimal:
    """Return zero for an empty portfolio and round half cents away from zero."""
    if not accounts:
        return ZERO
    mean = total_balance(accounts) / len(accounts)
    return mean.quantize(CENT, rounding=ROUND_HALF_UP)


def balance_by_account_type(accounts: Sequence[Account]) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = {}
    for account in accounts:
        kind = account.account_type
        totals[kind] = totals.get(kind, ZERO) + account.balance
    return totals


def balance_by_owner(accounts: Sequence[Account]) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = {}
    for account in accounts:
        owner = account.owner_id
        totals[owner] = totals.get(owner, ZERO) + account.balance
    return totals


def account_count_by_owner(accounts: Sequence[Account]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for account in accounts:
        owner = account.owner_id
        counts[owner] = counts.get(owner, 0) + 1
    return counts


def largest_account(accounts: Sequence[Account]) -> Account | None:
    """Break equal balances by choosing the lowest account ID."""
    return min(accounts, key=lambda a: (-a.balance, a.account_id), default=None)


def smallest_account(accounts: Sequence[Account]) -> Account | None:
    """Break equal balances by choosing the lowest account ID."""
    return min(accounts, key=lambda a: (a.balance, a.account_id), default=None)


def accounts_below_balance(accounts: Sequence[Account], threshold: Decimal) -> list[Account]:
    below = (account for account in accounts if account.balance < threshold)
    return sorted(below, key=lambda a: (a.balance, a.account_id))


def balance_distribution(accounts: Sequence[Account]) -> dict[str, int]:
    """Count accounts in mutually exclusive USD balance bands."""
    counts = {"negative": 0, "0 to <1000": 0, "1000 to <5000": 0, "5000+": 0}
    for account in accounts:
        if account.balance < ZERO:
            counts["negative"] += 1
        elif account.balance < 1000:
            counts["0 to <1000"] += 1
        elif account.balance < 5000:
            counts["1000 to <5000"] += 1
        else:
            counts["5000+"] += 1
    return counts


def build_portfolio_summary(
    accounts: Sequence[Account], low_balance_threshold: Decimal
) -> PortfolioSummary:
    """Summarize a collection of unique fictional accounts without changing it."""
    owner_counts = account_count_by_owner(accounts)
    largest = largest_account(accounts)
    smallest = smallest_account(accounts)
    low = accounts_below_balance(accounts, low_balance_threshold)
    return PortfolioSummary(
        account_count=len(accounts),
        customer_count=len(owner_counts),
        total=total_balance(accounts),
        average=average_balance(accounts),
        totals_by_type=balance_by_account_type(accounts),
        totals_by_owner=balance_by_owner(accounts),
        counts_by_owner=owner_counts,
        largest_account_id=largest.account_id if largest else None,
        smallest_account_id=smallest.account_id if smallest else None,
        balance_bands=balance_distribution(accounts),
        low_balance_ids=[account.account_id for account in low],
    )
