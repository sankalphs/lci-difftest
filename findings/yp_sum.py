"""Summarize one `lci run --json` result for the yp leg-cache tests.

Usage: python yp_sum.py <label> <result.json>
Prints one line: label, exit ok, cache.off, cache.stored, legs_cached, then
job/leg status, cached flag and reason, and task-cache warnings.
"""
import json
import sys

label, path = sys.argv[1], sys.argv[2]
try:
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
except Exception as e:  # noqa: BLE001
    print(f"{label}: unreadable json ({e})")
    sys.exit(0)
res = doc.get("result") or {}
err = doc.get("error") or {}
cache = res.get("cache") or {}
summ = res.get("summary") or {}
legs = []
for j in res.get("jobs") or []:
    for lg in j.get("legs") or []:
        legs.append(f"{j.get('key')}[{lg.get('index')}]={lg.get('status')}"
                    f"{'/CACHED' if lg.get('cached') else ''}"
                    f"{('(' + lg.get('reason') + ')') if lg.get('reason') else ''}")
    if not j.get("legs"):
        legs.append(f"{j.get('key')}={j.get('status')}({j.get('reason')})")
warn = [w for w in res.get("warnings") or [] if "cache" in w.lower()]
line = (f"{label}: ok={doc.get('ok')} err={err.get('code', '')} off={cache.get('off')!r} "
        f"stored={cache.get('stored')} legs_cached={summ.get('legs_cached')} | " + " ".join(legs))
if warn:
    line += " | warn: " + " ; ".join(warn)
print(line)
