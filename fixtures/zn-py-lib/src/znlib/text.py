from __future__ import annotations

import re


def word_count(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for w in re.findall(r"[a-z']+", text.lower()):
        counts[w] = counts.get(w, 0) + 1
    return counts


def longest_word(text: str):  # PLANTED: mypy --strict error (missing return annotation)
    words = re.findall(r"\w+", text)
    print("debug", len(words))
    return max(words, key=len) if words else None
