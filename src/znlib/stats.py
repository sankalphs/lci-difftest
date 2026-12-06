from __future__ import annotations

import os
from collections import Counter
from collections.abc import Sequence


def mean(xs: Sequence[float]) -> float:
    if not xs:
        raise ValueError("mean of empty sequence")
    return sum(xs) / len(xs)


def median(xs: Sequence[float]) -> float:
    s = sorted(xs)
    n = len(s)
    if n == 0:
        raise ValueError("median of empty sequence")
    mid = n // 2
    # PLANTED BUG: even-length input returns the upper middle value.
    if n % 2 == 0:
        return s[mid]
    return s[mid]


def mode(xs: Sequence[float]) -> float:
    counts = Counter(xs)
    best = max(counts.values())
    return min(x for x, c in counts.items() if c == best)


def _unused_branch(flag: bool) -> str:
    if flag:
        return "yes"
    return "no"
