#!/usr/bin/env python3
"""YR compact compare: python findings/yr_cmp.py <fixture>... -> per job: GitHub vs lci conclusion + marker diffs."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name in sys.argv[1:]:
    d = os.path.join(ROOT, 'out', name)
    g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
    w = json.load(open(os.path.join(d, 'windows.json'), encoding='utf-8'))
    l = json.load(open(os.path.join(d, 'linux.json'), encoding='utf-8'))
    print('#', name, 'runs:', ', '.join(f"{os.path.basename(r['path'])}={r['conclusion']}({r['id']})" for r in g['runs']))
    print('  lci exit win', w['exit'], 'linux', l['exit'], 'err', w['error'], l['error'])
    for side, x in (('win', w), ('linux', l)):
        for gp in x['gaps']:
            print(f"  gap {side}: {gp['job']} {gp['reason']}")
    keys = sorted(set(g['jobs']) | set(k for k in w['jobs'] if w['jobs'][k]['conclusion'] != 'skipped')
                  | set(k for k in l['jobs'] if l['jobs'][k]['conclusion'] != 'skipped'))
    for k in keys:
        gj = g['jobs'].get(k)
        loc = w if 'windows' in k else l
        lj = loc['jobs'].get(k)
        gc = gj['conclusion'] if gj else 'NO-GH-JOB'
        lc = lj['conclusion'] if lj else 'MISSING'
        gm = gj['markers'] if gj else {}
        lm = lj['markers'] if lj else {}
        diffs = [f"{m}: gh={gm.get(m)!r} lci={lm.get(m)!r}" for m in sorted(set(gm) | set(lm)) if gm.get(m) != lm.get(m)]
        flag = '' if (gc == lc and not diffs) else ' <<'
        print(f"  {k} gh={gc} lci={lc}{flag} {gj['url'] if gj and flag else ''}")
        for x in diffs[:6]:
            print('      ', x)
