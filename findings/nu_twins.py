"""NU: mutation twins of nu-f4: does a job and its mutated copy differ on GitHub, and in lci in the same way?"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nu_cmp as N
P = N.P
fx = 'nu-f4'
R = P.ROOT
g = json.load(open(f'{R}/out/{fx}/gh.json')); L, raw = P.lci_side(json.load(open(f'{R}/out/{fx}/linux.json'))['work'])
def norm(x, j):
    t = json.dumps(x, sort_keys=True, ensure_ascii=False, default=str)
    return re.sub(r'\b[0-9a-f]{32,64}\b|\d{6,}', 'N', re.sub(rf'\b{j}m\b', j, t))
def pick(S, w, j, val):
    return {re.sub(rf'^{w}.yml/{j}', '', k): norm(val(v), j.rstrip('m') if j.endswith('m') else j) for k, v in S.items() if re.match(rf'{w}\.yml/{j}(?![\w])', k)}
gv = lambda v: [v['conclusion'], v.get('markers') if not isinstance(v.get('markers'), dict) else sorted(v['markers'].items())]
lv = lambda v: [v.get('c') or v.get('conclusion') or v.get('status'), {k: v[k] for k in v if k in ('m', 'markers')}]
c = {}
for l in open(f'{R}/fixtures/{fx}/mutations.txt'):
    w, j, what = l.rstrip('\n').split(' ', 2)
    a = pick(g['jobs'], w, j, gv) != pick(g['jobs'], w, j + 'm', gv)
    b = pick(L, w, j, lv) != pick(L, w, j + 'm', lv)
    c[a, b] = c.get((a, b), 0) + 1
    if a != b: print(w, j, 'github changed', a, 'lci changed', b, what[:120])
print(c)
