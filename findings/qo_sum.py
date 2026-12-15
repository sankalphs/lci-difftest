#!/usr/bin/env python3
"""QO: list marker/name/result differences of a fixture with the case expressions (cases.json).
Usage: python findings/qo_sum.py <fixture> [linux|windows]"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx = sys.argv[1]
side = sys.argv[2] if len(sys.argv) > 2 else 'linux'
d = os.path.join(ROOT, 'out', fx)
g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
l = json.load(open(os.path.join(d, side + '.json'), encoding='utf-8'))
cf = os.path.join(ROOT, 'fixtures', fx, 'cases.json')
cases = json.load(open(cf, encoding='utf-8')) if os.path.exists(cf) else {}
gm, lm = {}, {}
for k, v in g['jobs'].items():
    for mk, mv in v['markers'].items():
        gm[mk] = mv
for k, v in l['jobs'].items():
    for mk, mv in v['markers'].items():
        lm[mk] = mv
n = 0
for mk in sorted(set(gm) | set(lm)):
    if gm.get(mk) != lm.get(mk):
        cid = mk[2:] if mk.startswith('r_') else mk
        print('%-8s GH=%-28r lci=%-28r %s' % (mk, gm.get(mk), lm.get(mk), cases.get(cid, '')[:110]))
        n += 1
gn = set(k for k in g['jobs'])
ln = set(k for k in l['jobs'] if l['jobs'][k]['conclusion'] != 'skipped' or 'os' not in (l['jobs'][k].get('reason') or ''))
for k in sorted(gn - ln):
    print('name only GH :', k, g['jobs'][k]['conclusion'])
for k in sorted(ln - gn):
    print('name only lci:', k, l['jobs'][k]['conclusion'], l['jobs'][k].get('reason'))
print('marker diffs', n, 'GH markers', len(gm), 'lci markers', len(lm))
print('lci error:', json.dumps(l.get('error'))[:300])
