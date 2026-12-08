"""Print DIFF:: markers for env variables whose upper-case name starts with a prefix.

A value that is a JSON object is printed with sorted keys, so key order does not matter.
"""
import json
import os
import sys

pre = sys.argv[1] if len(sys.argv) > 1 else "VQ_"
for k in sorted(os.environ, key=str.upper):
    if not k.upper().startswith(pre):
        continue
    v = os.environ[k]
    out = v
    if v.startswith("{"):
        try:
            out = json.dumps(json.loads(v), sort_keys=True, ensure_ascii=True)
        except ValueError:
            pass
    print("DIFF::%s=%s" % (k, json.dumps(out, ensure_ascii=True)))
