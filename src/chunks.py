"""Small helpers with version-gated planted bugs (no fallbacks)."""
import itertools


def chunks(items, n):
    return [list(b) for b in itertools.batched(items, n)]  # 3.12+


def first_error(errors):
    group = ExceptionGroup("many", errors)  # 3.11+
    return group.exceptions[0]
