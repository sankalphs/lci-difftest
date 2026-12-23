"""Compare the markers of out/<fx>/gh.json and linux.json with the expression of table.json. res.py [-o] <fx>...  (-o: also order-only differences)"""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); a = [x for x in sys.argv[1:] if x != '-o']
for fx in a:
    G, L = [json.load(open('%s/out/%s/%s.json' % (R, fx, k))) for k in ('gh', 'linux')]; T = json.load(open('%s/fixtures/%s/table.json' % (R, fx)))
    M = lambda r: {k: v for j in r['jobs'].values() for k, v in (j.get('markers') or {}).items()}
    g, l = M(G), M(L); fl = lambda v: ''.join(sorted(re.sub(r'\\n|\s', '', v or '')))
    print('##', fx, 'cases', len(T), 'gh', len(g), 'lci', len(l), 'only', sorted(set(g) ^ set(l))[:30], [r['url'] for r in G.get('runs', [])], json.dumps(L.get('error'))[:300])
    for k in sorted(set(g) | set(l)):
        if g.get(k) == l.get(k): continue
        o = fl(g.get(k)) == fl(l.get(k))
        if o and '-o' not in sys.argv: continue
        print(k, 'ORDER' if o else '', T.get(re.sub(r'^\w_', '', k)), '\n     GH ', (g.get(k) or '-')[:260], '\n     lci', (l.get(k) or '-')[:260])
    for j in sorted(set(G['jobs']) | set(L['jobs'])):
        x, y = [(r['jobs'].get(j) or {}).get('conclusion') for r in (G, L)]
        if x != y: print('JOB', j, 'GH', x, 'lci', y)
