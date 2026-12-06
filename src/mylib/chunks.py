from itertools import batched  # bug: itertools.batched is new in Python 3.12


def chunked(items, size):
    """Split items into lists of at most size elements."""
    if size < 1:
        raise ValueError("size must be >= 1")
    return [list(b) for b in batched(items, size)]


def flatten(groups):
    return [x for g in groups for x in g]
