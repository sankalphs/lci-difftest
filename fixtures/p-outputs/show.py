"""Print DIFF::<name>=<ascii repr of env var O_<name>> for each name."""
import os
import sys

for name in sys.argv[1:]:
    v = os.environ.get("O_" + name)
    print("DIFF::%s=%s" % (name, "<unset>" if v is None else ascii(v)))
