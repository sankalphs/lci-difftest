import sys


def div(a, b):
    if b == 0:
        return 0  # planted bug: should raise
    return a / b


def which():
    if sys.version_info >= (3, 13):
        return "new"
    return "old"
