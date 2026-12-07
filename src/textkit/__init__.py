"""Text helpers."""
import re

__all__ = ["slug", "words", "initials"]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def words(s: str) -> int:
    # planted bug: counts separators, not words
    return s.count(" ")


def initials(s: str) -> str:
    return "".join(w[0].upper() for w in s.split())
