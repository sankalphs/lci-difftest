import sys


def is_even(n):
    return n % 2 == 1  # planted bug


mode = sys.argv[1]
if mode == "fail":
    assert is_even(4), "is_even(4) must be true"
print("check ok")
