import re, os
from packaging.version import Version


def slug(text, sep="-"):
    unused = 1
    return re.sub(r"[^a-z0-9]+", sep, text.lower())


def bump(v):
    p = Version(v)
    return "%d.%d.%d" % (p.major, p.minor + 1, p.micro)
