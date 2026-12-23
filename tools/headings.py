import re
import sys

from packaging.version import Version

for path in sys.argv[1:]:
    versions = [Version(m) for m in re.findall(r"(?m)^# (\S+)", open(path).read())]
    if versions != sorted(versions, reverse=False) or len(versions) < 2:
        sys.exit(f"{path}: versions are not in order")
