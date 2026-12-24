#!/usr/bin/env python3
"""ml_cmp.py <fixture> [-a] [modes]: GitHub against lci modes, job by job: conclusion, markers, failing step."""
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n = sys.argv[1]; al = '-a' in sys.argv
modes = [a for a in sys.argv[2:] if a != '-a'] or ['default', 'isolate']
V = os.environ.get('MLS', '') + '/v/ml'
def rd(p):
    try: return json.load(open(p))
    except FileNotFoundError: return None
g = rd(f'{R}/out/{n}/gh.json'); L = {m: rd(f'{R}/out/{n}/ml-{m}.json') for m in modes}
if g:
    for r in g['runs']: print('RUN', os.path.basename(r['path']), r['conclusion'], r['url'])
for m in modes:
    if L[m]: print('LCI', m, 'exit', L[m]['exit'], str(L[m]['error'])[:600] if L[m]['error'] else '', len(L[m]['jobs']))
def pn(v):  # host and container paths to names
    if v is None: return v
    M = os.environ.get('MLS', '//')
    for a, b in ((r'/__w/([^/"\s]+)/\1(?![\w-])', '<CW>'), (r'/home/runner/work/lci-difftest/lci-difftest', '<HW>'), (re.escape(M) + r'/work/\w+/fx_[\w-]+?-[0-9a-f]{8}', '<HW>'), (re.escape(M) + r'/tmp/lci-(?:temp-\d+|slots/[^/"\s]+/temp)', '<HT>'), (r'/home/runner/work/_temp', '<HT>'),
                 (r'/opt/hostedtoolcache', '<HTC>'), (re.escape(M) + r'/home/\.cache/lci/toolcache', '<HTC>'), (r'/home/runner/work/lci-difftest', '<HP>'), (re.escape(M) + r'/work/\w+', '<HP>'), (r'(set_env|set_output|add_path|step_summary|save_state)_[0-9a-f-]{36}', r'<\1>')):
        v = re.sub(a, b, v)
    return v
def norm(k): return re.sub(r'\.ya?ml/', '/', k)
G = {norm(k): v for k, v in (g or {'jobs': {}})['jobs'].items()}
keys = list(G)
for m in modes:
    for k in (L[m] or {'jobs': {}})['jobs']:
        if norm(k) not in keys: keys.append(norm(k))
def fs(j): return ','.join(s[0] for s in j['steps'] if s[1] == 'failure')[:70]
same = 0
for k in keys:
    a = G.get(k); out = []
    for m in modes:
        if not L[m]: continue
        b = {norm(x): y for x, y in L[m]['jobs'].items()}.get(k)
        ac = a and a['conclusion']; bc = b and b['conclusion']
        if ac != bc: out.append(f'  {m}: GH {ac} [{a and fs(a)}] / lci {bc} [{b and fs(b)}] {(b or {}).get("error","")[:230]} {(b or {}).get("reason","")}')
        am = (a or {}).get('markers', {}); bm = {x: y.replace(V, '/tmp/ml') for x, y in (b or {}).get('markers', {}).items()}
        for x in list(am) + [y for y in bm if y not in am]:
            if x.endswith('names') and am.get(x) and bm.get(x):
                p, q = set(am[x].split()), set(bm[x].split())
                if p != q: out.append(f'  {m}: {x} only GH {sorted(p - q)} only lci {sorted(q - p)}')
                continue
            if pn(am.get(x)) != pn(bm.get(x)): out.append(f'  {m}: {x}\n      GH  {str(pn(am.get(x)))[:700]}\n      lci {str(pn(bm.get(x)))[:700]}')
    if out: print('#', k, ac); print('\n'.join(out))
    else:
        same += 1
        if al: print('=', k, a and a['conclusion'], a and a['markers'])
print('same', same, 'of', len(keys))
