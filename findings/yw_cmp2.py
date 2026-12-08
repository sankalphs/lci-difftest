"""YW compare for per-file fixtures: gh.json vs out/yw-pre/{win,lin}-<short>.json.

python findings/yw_cmp2.py <fixture> <short>
Prints per file: GitHub run conclusion / lci error code, and marker diffs per OS.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, short = sys.argv[1], sys.argv[2]
g = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))
ghrun = {r['path'].split('/')[-1]: (r['conclusion'], r['id']) for r in g['runs']}
for host, osn in [('win', 'windows'), ('lin', 'ubuntu')]:
    r = json.load(open(os.path.join(ROOT, 'out', 'yw-pre', f'{host}-{short}.json'), encoding='utf-8'))
    for f, v in sorted(r.items()):
        gm, lm = {}, {}
        gjobs = [j for leg, j in g['jobs'].items() if leg.startswith(f + '/') and osn in leg]
        for j in gjobs:
            gm.update(j['markers'])
        for leg, j in v['jobs'].items():
            if osn in leg:
                lm.update(j['markers'])
        e = v['error']
        code = e.get('code') if isinstance(e, dict) else e
        g_refused = not gjobs
        l_refused = code == 'config.workflow_invalid'
        if gm != lm or g_refused != l_refused:
            ks = sorted(set(gm) | set(lm))
            d = {k: (gm.get(k), lm.get(k)) for k in ks if gm.get(k) != lm.get(k)}
            msg = (e.get('message') if isinstance(e, dict) else '') or ''
            print(f'{host} {f} GH={ghrun.get(f)} jobs={len(gjobs)} | lci={code} {msg[-90:]} | {d}')
