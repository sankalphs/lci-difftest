#!/usr/bin/env python3
"""Compare the markers of mo-min fixtures: mo_mcmp.py <fx> <tag> [tag...]"""
import json, sys
fx, tags = sys.argv[1], sys.argv[2:]
def ld(t):
    d = json.load(open(f'out/{fx}/{t}.json')); r = {}
    for k, j in d['jobs'].items():
        for m, v in j['markers'].items(): r[k.split('/',1)[1], m] = v
        r[k.split('/',1)[1], '~job'] = j.get('conclusion') or j.get('status')
    return d, r
g, G = ld('gh'); L = [ld(t)[1] for t in tags]
print('##', fx, g.get('run_url') or g.get('url') or [k for k in g if k != 'jobs'])
for k in sorted(set(G) | set(k for l in L for k in l)):
    v = [G.get(k)] + [l.get(k) for l in L]
    s = [str(x).replace('success', 'ok').replace('failure', 'FAIL') if x is not None else '-' for x in v]
    print('  ', '  ' if len(set(s)) == 1 else '**', '/'.join(k), ' | '.join(s))
