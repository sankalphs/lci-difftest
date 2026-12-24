#!/usr/bin/env python3
"""MX: compare the stored views of mx_run.py with GitHub (out/mx-g<NN>/gh.json): conclusion and DIFF lines of each leg.

MX=<work folder> mx_gh.py <first seed> <last seed>      (from the root of lci-difftest)
"""
import glob, json, os, re, sys
MX = os.environ['MX']
legs = marks = views = bad = 0
for seed in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
    g = json.load(open(f'out/mx-g{seed:02d}/gh.json'))['jobs']
    for f in sorted(glob.glob(f'{MX}/fuzz/s{seed}-*.json')):
        v = json.load(open(f)); views += 1
        L = {}
        for k, x in v.items():
            if k.startswith('leg ') and ' step ' not in k:
                key = k[4:]
                file, _, rest = key.partition('/')
                m = {}
                for kk, s in v.items():
                    if kk.startswith(k + ' step '):
                        for line in s[7].splitlines():
                            if line.startswith('DIFF::') and '=' in line:
                                a, b = line[6:].split('=', 1)
                                m[a] = b.strip()
                L[rest] = (x[0], m)
        for k, j in g.items():
            name = k.partition('/')[2]
            hit = [x for x in L if x == name or x.partition(' ')[2] == name]
            if not hit:
                if j['conclusion'] != 'skipped':
                    bad += 1; print(os.path.basename(f), 'no leg for', name, j['conclusion'], sorted(L)[:12])
                continue
            st, m = L[hit[0]]; legs += 1
            st = {'passed': 'success', 'failed': 'failure'}.get(st, st)
            if st != j['conclusion']:
                bad += 1; print(os.path.basename(f), name, 'conclusion', j['conclusion'], '| lci', st)
            for a in sorted(set(m) | set(j['markers'])):
                marks += 1
                p, q = j['markers'].get(a), m.get(a)
                if p is not None and p.strip() != q:
                    bad += 1; print(os.path.basename(f), name, a, '\n    github', repr(p)[:200], '\n    lci   ', repr(q)[:200])
                elif p is None:
                    bad += 1; print(os.path.basename(f), name, a, 'only in lci', q[:100])
print('views', views, 'legs', legs, 'values', marks, 'differences', bad)
