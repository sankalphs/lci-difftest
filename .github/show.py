"""Print env vars whose names start with one of the given prefixes as DIFF:: markers (JSON-escaped)."""
import hashlib
import json
import os
import sys

prefixes = tuple(sys.argv[1:]) or ("S_",)
for k in sorted(os.environ):
    if not k.upper().startswith(prefixes):
        continue
    v = os.environ[k]
    key = k.upper()
    if key.endswith("_ALL"):
        try:
            d = json.loads(v)
            d = {n: (("len%d" % len(x)) if n.upper() == "UZ_LONG" else x) for n, x in d.items() if n.upper().startswith("UZ_")}
            v = json.dumps(sorted(d.items()), ensure_ascii=True)
        except ValueError as e:
            v = "notjson:" + str(e)[:60]
    elif "LONG" in key:
        v = "len%d sha=%s" % (len(v), hashlib.sha256(v.encode()).hexdigest()[:16])
    else:
        v = json.dumps(v, ensure_ascii=True)
    print("DIFF::%s=%s" % (key.lower(), v))
