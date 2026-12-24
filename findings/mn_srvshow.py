"""MN: compare job name / if / continue-on-error of a fixture of mn_srv.py with the same expression in a step env.   python3 findings/mn_srvshow.py <fixture> [gh]"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mn_meta as M
fx = sys.argv[1]
W = json.load(open(f'{M.ROOT}/fixtures/{fx}/.github/workflows/s.yml'))['jobs']
if 'gh' in sys.argv:
    J = json.load(open(f'{M.ROOT}/out/{fx}/gh.json'))['jobs']
    R = {}
    for k, v in J.items():
        n = k.split('/', 1)[1]
        R[n.split(' ')[0]] = (n, v['conclusion'], v['markers'], v['steps'])
else:
    M.clean = lambda s: s
    j = M.lci(M.make(fx, 'BASE'), '--no-cache', limit=110)
    if 'result' not in j or not j['result']:
        raise SystemExit(str(j)[:600])
    R = {}
    for q in json.load(open(j['result']['log_dir'] + '/result.json'))['jobs']:
        l = q['legs'][0] if q.get('legs') else q
        mk = {}
        for s in l.get('steps') or []:
            if s.get('log') and os.path.exists(os.path.join(j['result']['log_dir'], s['log'])):
                mk.update(re.findall(r'(?m)^DIFF::(\w+)=(.*)$', open(os.path.join(j['result']['log_dir'], s['log']), errors='replace').read()))
        R[q['id']] = (l.get('name') or q['name'], l.get('conclusion') or l.get('status'), mk, None)
I, T, n = R['all'][2], R['res'][2], 0
for k, v in sorted(R.items()):
    if k[0] != 'k':
        continue
    n += 1
    if (v[1] != 'skipped') != (I['I' + k[1:]] == 'true'):
        print(k, 'if', W[k]['if'], v[1], I['I' + k[1:]])
    if 'a' in v[2]:
        a = json.loads(v[2]['a'])
        nm = re.sub(r'^k\d+ <', '', v[0])
        if nm != a[0] + '>':
            print(k, 'name', W[k]['name'], repr(v[0]), repr(a[0]))
        if len(a) > 1 and T[k] != ('success' if a[1] == 'true' else 'failure'):
            print(k, 'coe', W[k]['continue-on-error'], a[1], T[k])
print(n, 'jobs', sum(v[1] == 'skipped' for v in R.values()), 'skipped')
