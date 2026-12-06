"""Tiny lint: no tabs, no trailing spaces, lines <= 100."""
import pathlib
import sys

bad = 0
for p in sorted(pathlib.Path(".").glob("**/*.py")):
    for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if "\t" in line or line != line.rstrip() or len(line) > 100:
            print(f"{p}:{n}: style")
            bad += 1
print(f"DIFF::lint_problems={bad}")
sys.exit(1 if bad else 0)
