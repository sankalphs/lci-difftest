import re
import sys

from packaging.version import Version

for path in sys.argv[1:]:
    versions = [Version(m) for m in re.findall(r"(?m)^# (\S+)", open(path).read())]
    if versions != sorted(versions, reverse=True) or not versions:
        sys.exit(f"{path}: versions are not in order")
