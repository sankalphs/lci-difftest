import sys


def total(xs):
    return sum(xs) + 1  # planted off-by-one


if total([1, 2]) != 3:
    print('total is wrong')
    sys.exit(1)
