"""Text helpers.

>>> slug("Grüße aus Köln")
'grusse-aus-koln'
>>> wrap("a b c", 3)
['a b', 'c']
>>> sorted({"b": 1, "a": 2})
['a', 'b']
"""
import re
import textwrap
import unicodedata


def slug(s):
    """
    >>> slug("A  B")
    'a-b'
    >>> slug("")
    Traceback (most recent call last):
      ...
    ValueError: empty
    """
    if not s:
        raise ValueError("empty slug")
    s = unicodedata.normalize("NFKD", s.replace("ß", "ss")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def wrap(s, n):
    return textwrap.wrap(s, n)
