def add(a, b):
    return a + b


def div(a, b):
    return a / b


def mean(values):
    # Planted bug: off by one in the divisor.
    return sum(values) / (len(values) + 1)
