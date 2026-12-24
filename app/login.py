"""Token of the command line tool: in the keyring, else in the environment."""
import os

import keyring
import keyring.errors


def token(user="dev"):
    return keyring.get_password("acme-cli", user)


def token_or_env(user="dev"):
    try:
        return keyring.get_password("acme-cli", user) or os.environ.get("ACME_TOKEN")
    except keyring.errors.KeyringError:
        return os.environ.get("ACME_TOKEN")


def login(user, value):
    keyring.set_password("acme-cli", user, value)


def whoami():
    t = token_or_env()
    return f"logged in with {t}" if t else "not logged in"
