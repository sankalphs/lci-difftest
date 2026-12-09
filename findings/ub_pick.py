#!/usr/bin/env python3
"""UB: keep candidate fixtures (ub-cand.txt lines: size issue fixture args...) that the plain harness ran."""
import collections, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [l.split(' ', 3) for l in open(sys.argv[1]).read().splitlines()]
good, bad = [], {}
for sz, iss, fx, rest in rows:
    p = os.path.join(ROOT, 'out', fx, 'windows.json')
    if not os.path.exists(p):
        bad[fx] = 'nowin'
        continue
    w = json.load(open(p, encoding='utf-8'))
    wk = (w.get('work') or '').replace('\\', '/')
    if re.search(r'lci-difftest-work/fx_' + re.escape(fx) + '-', wk):
        good.append((int(sz), int(iss), fx))
    else:
        bad[fx] = wk
print(len(good), 'good', len(bad), 'other')
print(collections.Counter(re.sub(r'[^/]*$', '', v)[-40:] for v in bad.values()).most_common(8))
json.dump(good, open(sys.argv[2], 'w'))
