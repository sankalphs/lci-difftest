"""List xz cases without a marker in an xk_tool local result: python findings/xz_missing.py <fx> <side>"""
import json, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cases = json.load(open(os.path.join(ROOT, 'findings', 'xz_cases.json'), encoding='utf-8'))
res = json.load(open(os.path.join(ROOT, 'out', sys.argv[1], f'xk-{sys.argv[2]}.json'), encoding='utf-8'))
mk = {}
for f, r in res.items():
    for lg in r['legs']:
        mk.update(lg['markers'])
        if lg['error']:
            print(f, lg['job'], lg['status'], lg['error'][:200])
miss = [c for c in cases if c not in mk]
print('missing', len(miss))
for c in [m for m in miss if not m.startswith(sys.argv[3] if len(sys.argv) > 3 else "@")]:
    print(c, cases[c])
