import os
import sys

v = os.environ.get("TOOL_VERSION", "")
print("DIFF::tool_version=" + repr(v))
if v != "1.2.3":
    print("version mismatch", file=sys.stderr)
    sys.exit(1)
