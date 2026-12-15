def add(a, b):
    return a + b


def mul(a, b):
    # planted bug: off by one
    return a * b + 1
