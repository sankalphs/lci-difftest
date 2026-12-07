"""Emit a dynamic test matrix, as a 'setup' job in many projects does."""
import json

suites = [
    # name, experimental, timeout (minutes)
    ("unit", False, 5),
    ("lint", False, 5),          # PLANTED: fails with exit 2
    ("nightly-deps", True, 5),   # experimental: fails, continue-on-error
    ("step-timeout", True, 5),   # a step exceeds its own timeout-minutes
]
include = []
for os_ in ("ubuntu-latest", "windows-latest"):
    for name, exp, timeout in suites:
        include.append({"os": os_, "suite": name, "experimental": exp, "timeout": timeout})
print("matrix=" + json.dumps({"include": include}, separators=(",", ":")))
print("run-slow=false")
