#!/usr/bin/env python3
"""Compare all DIFF:: markers and job results of out/<fx>/gh.json and linux.json. Usage: pi_cmp.py <fx>..."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fx in sys.argv[1:]:
    G, L = [json.load(open('%s/out/%s/%s.json' % (ROOT, fx, k))) for k in ('gh', 'linux')]
    def M(r): return {k: v for j in r['jobs'].values() for k, v in (j.get('markers') or {}).items()}
    g, l = M(G), M(L)
    n = 0
    print('##', fx, 'gh', len(g), 'lci', len(l), 'lci error', json.dumps(L.get('error'))[:600])
    print('runs', json.dumps(G.get('runs') or G.get('run') or '')[:1500])
    miss = [k for k in sorted(set(g) ^ set(l))]
    print('  only in one', len(miss), miss[:12])
    for k in sorted(set(g) & set(l) if len(miss) > 40 else set(g) | set(l)):
        if g.get(k) != l.get(k):
            n += 1; print('  ', k, '\n      GH ', (g.get(k) or '-')[:400], '\n      lci', (l.get(k) or '-')[:400])
    print('  diffs', n)
