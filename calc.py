def add(a, b):
    return a + b


def mean(xs):
    return sum(xs) // len(xs)  # planted bug: integer division
