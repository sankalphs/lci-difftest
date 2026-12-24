import os
import keyring
from keyring.errors import KeyringError

try:
    token = keyring.get_password("acme-cli", "dev")
except KeyringError:                 # no keyring: use the variable
    token = os.environ.get("ACME_TOKEN")
print("logged in with " + token if token else "not logged in")
