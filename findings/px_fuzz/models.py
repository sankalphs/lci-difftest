"""Compare parsed models of files that both accept in the sweeps: jobs, needs, step counts, uses."""
import sys, json, collections
from pxlib import *
for s in sys.argv[1:]:
    D = json.load(open(f'{PX}/sweep-{s}.json')); L, O = D['L'], D['O']; c = collections.Counter(); ex = {}
    for k in L:
        if L[k].get('phase') in ('PANIC', 'HANG'): print(L[k]['phase'], k, L[k].get('msg', '')[:200])
        if not (L[k]['ok'] and O[k]['ok']): continue
        a, b = L[k]['model'], O[k]['model']
        d = []
        if set(a['jobs'] or {}) != set(b['jobs']): d.append('jobs')
        else:
            for j in b['jobs']:
                for f in ('needs', 'steps', 'uses'):
                    if (a['jobs'][j].get(f) or None) != (b['jobs'][j].get(f) or None): d.append(f)
        ea, eb = set(a['events'] or {}), set(b['events'])
        if ea != eb: d.append('events')
        if a.get('invalid'): d.append('invalid')
        d = ','.join(sorted(set(d)))
        if d: c[d] += 1; ex.setdefault(d, []).append((k, a if len(str(a)) < 300 else {x: a[x] for x in a if x != 'jobs'}, b if len(str(b)) < 300 else b['events']))
    print(s, c)
    for d in ex:
        for e in ex[d][:6]: print('  ', d, str(e)[:700])
