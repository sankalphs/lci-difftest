import json
import os
import sys

# python ctxkeys.py <tag>: the exact keys (and short values) of the env
# context in $CTXJSON whose name starts with "uc" (any case).
tag = sys.argv[1]
ctx = json.loads(os.environ.get("CTXJSON") or "{}")
keys = sorted(k for k in ctx if k.lower().startswith("uc"))
print("DIFF::%s=%s" % (tag, ",".join("%s:%s" % (k, ctx[k]) for k in keys) or "none"))
