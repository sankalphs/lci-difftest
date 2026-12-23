"""Differences where both sides have the marker, and the marker groups that only one side has. vdiff.py <fx>..."""
import json, os, re, sys, collections
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for fx in sys.argv[1:]:
    G, L = [json.load(open('%s/out/%s/%s.json' % (R, fx, k))) for k in ('gh', 'linux')]; T = json.load(open('%s/fixtures/%s/table.json' % (R, fx)))
    M = lambda r: {k: v for j in r['jobs'].values() for k, v in (j.get('markers') or {}).items()}
    g, l = M(G), M(L); print('##', fx, 'equal', sum(g[k] == l.get(k) for k in g), 'of', len(g))
    for a, b, n in ((g, l, 'GH only'), (l, g, 'lci only')): print(n, dict(collections.Counter(re.sub(r'\d\d$', '', k.split('_0')[0]) for k in a if k not in b)))
    for k in g:
        if k in l and g[k] != l[k]: print(k, ascii(T.get(k[2:]))[:200], '\n   GH ', ascii(g[k])[:300], '\n   lci', ascii(l[k])[:300])
    for k in sorted(set(G['jobs']) | set(L['jobs'])):
        a, b = [(x['jobs'].get(k) or {}).get('conclusion') for x in (G, L)]
        if a != b: print('JOB', k[:100], 'GH', a, 'lci', b)
