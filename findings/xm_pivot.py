#!/usr/bin/env python3
"""XM: pivot of one fixture: per workflow, one letter per ref. R ran/run, - none/skip, X refused, U lci unknown (runs).
Prints only workflows where a side differs from GitHub.  python findings/xm_pivot.py <fixture> [--all]"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
o = os.path.join(ROOT, 'out', name)
m = json.load(open(os.path.join(o, 'xm-meta.json'), encoding='utf-8'))
g = json.load(open(os.path.join(o, 'xm-gh.json'), encoding='utf-8'))
sides = {s: json.load(open(os.path.join(o, f'xm-{s}.json'), encoding='utf-8')) for s in ('windows', 'linux')
         if os.path.exists(os.path.join(o, f'xm-{s}.json'))}
refs = [r['ref'] for r in m['refs']]
files = sorted(os.listdir(os.path.join(ROOT, 'fixtures', name, '.github', 'workflows')))


def gl(ref, f):
    s = g.get(ref, {}).get(f, {}).get('state', 'none')
    return {'ran': 'R', 'none': '-', 'refused': 'X'}[s]


def ll(x, f):
    if f in x.get('refused', {}):
        return 'X'
    w = x.get('wf', {}).get(f)
    if w is None:
        return '?'
    return {'no-match': '-', 'unknown': 'U', 'match': 'R', 'none': 'R'}.get(w['filter'], w['filter'])


print('refs:', ' '.join(f'{i}={r}' for i, r in enumerate(refs)))
for f in files:
    gs = ''.join(gl(r, f) for r in refs)
    row = {s: ''.join(ll(x.get(r, {}), f) for r in refs) for s, x in sides.items()}
    norm = {s: v.replace('U', 'R') for s, v in row.items()}
    if '--all' in sys.argv or any(v != gs for v in norm.values()):
        print(f'{f[:-4]:14} gh={gs} ' + ' '.join(f'{s[0]}={v}' for s, v in row.items()))
