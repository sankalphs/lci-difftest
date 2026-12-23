#!/usr/bin/env python3
"""Compact compare of a fixture: one line per job, GitHub | lci. Usage: pc_cmp.py [-d] <fixture>...  (-d: differences only)"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
only = '-d' in sys.argv
for fx in [a for a in sys.argv[1:] if a != '-d']:
    o = os.path.join(ROOT, 'out', fx)
    try:
        g, l = json.load(open(o + '/gh.json')), json.load(open(o + '/linux.json'))
    except OSError as e:
        print(fx, e); continue
    print('##', fx, 'lci exit', l['exit'], json.dumps(l.get('error'))[:700] if l.get('error') else '')
    def fmt(j):
        if not j: return '-'
        m = ' '.join(f'{k}={v}' for k, v in sorted(j['markers'].items()))
        return f"{j['conclusion']} [{m}]"
    runs = {}
    for r in g['runs']:
        runs[os.path.basename(r['path'])] = r
    keys = sorted(set(g['jobs']) | set(l['jobs']))
    seen = set()
    for k in keys:
        a, b = fmt(g['jobs'].get(k)), fmt(l['jobs'].get(k))
        seen.add(k.split('/')[0])
        if only and a == b: continue
        r = runs.get(k.split('/')[0], {})
        print(('=  ' if a == b else '!= ') + k, r.get('id', ''), '\n    GH ', a if a != '-' else '- run:' + str(r.get('conclusion')), '\n    lci', b, (l['jobs'].get(k) or {}).get('error', '')[:300])
    for w, r in runs.items():
        if w not in seen: print('.. ', w, r['id'], r['conclusion'], 'no jobs on GitHub, none in lci')
    if l['gaps']: print('   gaps', json.dumps(l['gaps'])[:1500])
