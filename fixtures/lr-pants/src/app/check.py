import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from lib.greet import GREETING
assert GREETING == "hello", GREETING
assert "GITHUB_ACTIONS" not in os.environ
print("ok", os.environ.get("API_URL"))
