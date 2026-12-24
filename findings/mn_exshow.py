"""MN: run a fixture of mn_expr.py in lci, or read its GitHub run, and list the places that disagree.   python3 findings/mn_exshow.py <fixture> [gh]"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mn_meta as M
fx = sys.argv[1]
W = json.load(open(f'{M.ROOT}/fixtures/{fx}/.github/workflows/ex.yml'))
if 'gh' in sys.argv:
    J = json.load(open(f'{M.ROOT}/out/{fx}/gh.json'))['jobs']
    R = {k: (v['conclusion'], list(v['markers'].items()), [s for s in v['steps'] if s[1] == 'failure']) for k, v in J.items()}
else:
    t, g = M.table(M.lci(M.make(fx, 'BASE'), '--no-cache', limit=110))
    print({k: v for k, v in g.items() if v})
    R = {k[0]: (v['c'], v['m'], [s for s in v['steps'] if s[1] == 'failure'], v['ann']) for k, v in t.items()}
n = 0
for k, v in R.items():
    if v[0] != 'success':
        print(k[:60], v[0], v[2], v[3:] and str(v[3])[:600])
    d = dict(v[1])
    o = {}
    for q, x in v[1]:
        m = re.fullmatch(r'(j\d+)\.(\d+)\.(\w)', q)
        if m:
            e = W['jobs'][m[1]]['steps'][-1]['env'][f'A{int(m[2])}']
            print('  ', q, M.short(d[f'{m[1]}.{m[2]}'], 160), '->', M.short(x, 160), '   ', e[:300])
        m = re.fullmatch(r'(j\d+)\.o(\d+)', q)
        if m:
            a = dict(next(w for kk, w in R.items() if kk.split('/')[1].split(' ')[0] == m[1])[1]).get(f'{m[1]}.{int(m[2]):02}')
            if a != x:
                print('   out', q, M.short(a, 160), '->', M.short(x, 160), '   ', W['jobs'][m[1]]['outputs'][f'o{m[2]}'][:300])
        n += 1
print(n, 'values')
