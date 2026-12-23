import os
from calc import grade
MODE = os.environ.get("MODE", "strict")
def test_a(): assert grade(95, MODE) == "A"
def test_low(): assert grade(10, MODE) == {"strict": "F", "lax": "B", "bad": "C"}[MODE]
