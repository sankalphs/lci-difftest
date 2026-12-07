#!/usr/bin/env python3
"""pr_local.py (same arguments), then `lci plan --json` with the same event flags in the same work tree.
The plan goes to <out>.plan.json. Runs on Windows and in WSL."""
import json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pr_local  # noqa: E402

argv = list(sys.argv)
pr_local.main()
out = argv[6]
res = json.load(open(out, encoding='utf-8'))
cmd = res['cmd']
i = cmd.index('--no-cache') + 1
plan = [cmd[0], 'plan', '--json'] + cmd[i:]
p = subprocess.run(plan, cwd=res['work'], capture_output=True, text=True, encoding='utf-8', errors='replace')
try:
    doc = json.loads(p.stdout)
except Exception:
    doc = {'raw': p.stdout[-2000:], 'stderr': p.stderr[-2000:]}
doc['cmd'] = plan
json.dump(doc, open(out[:-5] + '.plan.json', 'w', encoding='utf-8'), indent=1)
