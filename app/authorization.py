from .models import Account, Role, User


def can_access_account(user: User, account: Account) -> bool:
    if user.role is Role.CUSTOMER:
        return account.owner_id == user.user_id
    if user.role is Role.BANKER:
        return account.owner_id in user.assigned_customer_ids
    return user.role is Role.ADMINISTRATOR
