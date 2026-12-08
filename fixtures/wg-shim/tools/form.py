"""Print the FORM of path values, not the values: DIFF::form_<name>=<class>.

Usage: python form.py name value [name value ...]   (or name=@ENV to read env var ENV)
Class: kind[.bs][.fs][.trail][.tilde][.sp]
  kind: W (C:\\ upper drive), w (lower drive), M (C:/), m (c:/), msys (/c/... or /tmp...),
        posix (/...), unc (\\\\...), rel, empty
"""
import os
import re
import sys


def form(v):
    if v == "":
        return "empty"
    if re.match(r"^[A-Z]:\\", v):
        k = "W"
    elif re.match(r"^[a-z]:\\", v):
        k = "w"
    elif re.match(r"^[A-Z]:/", v):
        k = "M"
    elif re.match(r"^[a-z]:/", v):
        k = "m"
    elif re.match(r"^/[a-zA-Z](/|$)", v) or re.match(r"^/tmp(/|$)", v):
        k = "msys" if os.name == "nt" or os.environ.get("RUNNER_OS") == "Windows" else "posix"
    elif v.startswith("/"):
        k = "posix"
    elif v.startswith("\\\\"):
        k = "unc"
    else:
        k = "rel"
    rest = v[2:] if re.match(r"^[A-Za-z]:", v) else v
    if "\\" in rest:
        k += ".bs"
    if "/" in rest:
        k += ".fs"
    if len(v) > 3 and v[-1] in "/\\":
        k += ".trail"
    if "~" in v:
        k += ".tilde"
    if " " in v:
        k += ".sp"
    return k


a = sys.argv[1:]
for i in range(0, len(a) - 1, 2):
    name, val = a[i], a[i + 1]
    if val.startswith("@"):
        val = os.environ.get(val[1:], "")
    print(f"DIFF::form_{name}={form(val)}")
