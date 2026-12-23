import json, sys, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for fx in sys.argv[1:]:
    G, L = [json.load(open('%s/out/%s/%s.json' % (R, fx, k))) for k in ('gh', 'linux')]; T = json.load(open('%s/fixtures/%s/table.json' % (R, fx)))
    M = lambda r: {k: v for j in r['jobs'].values() for k, v in (j.get('markers') or {}).items()}
    g, l = M(G), M(L); print('##', fx, len(T), 'gh ok', len(g), 'lci ok', len(l), [x['url'] for x in G['runs']])
    for k, t in T.items():
        if g.get(k) != l.get(k): print('%-8s %-50s GH %-40s lci %s' % (k, ascii(t), ascii(g.get(k, 'ERROR')), ascii(l.get(k, 'ERROR'))))
