import json, os, re, sys, ast
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); fx = sys.argv[1]
G, L = [json.load(open('%s/out/%s/%s.json' % (R, fx, k))) for k in ('gh', 'linux')]; T = json.load(open(os.environ['NA'] + '/agg_table.json'))
M = lambda r: {k: v for j in r['jobs'].values() for k, v in (j.get('markers') or {}).items()}
g, l = M(G), M(L); print([(x['url'], x['conclusion']) for x in G['runs']], 'gh', len(g), 'lci', len(l), sorted(set(g) ^ set(l)))
for k in sorted(set(g) & set(l)):
    if g[k] == l[k]: continue
    it = T[k[3:]]; a, b = ast.literal_eval(g[k]), ast.literal_eval(l[k])
    if 'num' in k: a, b = [x.strip()[1:-1].strip().split(',') for x in (a, b)]
    elif 'esc' in k: a, b = [re.findall(r'\\u[0-9a-f]{4}|\\.|[^\\"]', x) for x in (a, b)]
    else: a, b = a.split(' '), b.split(' ')
    d = [(it[i], a[i].strip(), b[i].strip()) for i in range(min(len(a), len(b), len(it))) if a[i] != b[i]]
    print(k, 'len', len(a), len(b), len(it), 'diffs', len(d)); [print('    ', ascii(x)) for x in d[:int(os.environ.get('SHOW', 12))]]
