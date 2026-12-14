"""Run from the repository root with python -m scripts.generate_credentials."""
import json
import os
import secrets

from app.auth import CREDENTIALS
from app.data import USERS


def generate(path=CREDENTIALS):
    values = {user.username: secrets.token_urlsafe(32) for user in USERS.values()}
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        json.dump(values, file, indent=2)


if __name__ == "__main__":
    try:
        generate()
    except FileExistsError:
        raise SystemExit("Credentials already exist. Refusing to overwrite.") from None
