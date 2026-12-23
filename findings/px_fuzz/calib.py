"""Calibration: every fixture workflow file through lci and the oracle; compare with GitHub results in out/*/gh.json."""
import glob, json, os, sys, collections, re
from pxlib import *
R = os.path.dirname(os.path.dirname(HERE))
cases = {}
for f in glob.glob(R + '/fixtures/*/.github/workflows/*.y*ml'):
    if os.path.isfile(f) and os.path.getsize(f) < 600000:
        p = f.split('/fixtures/')[1].split('/')
        cases[p[0] + '/' + p[-1]] = open(f, 'rb').read()
print(len(cases))
L, O = lci(cases), oracle(cases)
truth = {}
for g in glob.glob(R + '/out/*/gh.json'):
    n = g.split('/')[-2]
    d = json.load(open(g))
    have = {k.split('/')[0] for k in d['jobs']}
    for r in d['runs']:
        b = os.path.basename(r['path'])
        truth[n + '/' + b] = b in have
for k in L:
    if 'workflow was not found' in (L[k].get('msg') or ''):
        L[k]['ok'] = True
json.dump({'L': L, 'O': O, 'T': truth}, open(PX + '/calib.json', 'w'))
c = collections.Counter()
ex = collections.defaultdict(list)
for k in cases:
    key = (L[k]['ok'], O[k]['ok'], truth.get(k))
    c[key] += 1
    ex[key].append(k)
for k, v in c.most_common():
    print('lci', k[0], 'oracle', k[1], 'github', k[2], v)
for k in ex:
    if k[2] is not None and (k[0] != k[2]):
        print('== lci != github', k)
        for x in ex[k][:40]:
            print('  ', x, '| L', (L[x].get('msg') or '')[:110], '| O', (O[x].get('msg') or '')[:110])
