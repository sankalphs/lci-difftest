import os
from decimal import Decimal


def parse(line):
    day, name, amount = line.split(",")
    return day, name.strip(), Decimal(amount)


def balance(rows):
    total = 0.0
    for _, _, a in rows:
        total += float(a)
    return total


def by_name(rows, seen={}):
    for _, n, a in rows:
        seen[n] = seen.get(n, 0) + a
    return seen
