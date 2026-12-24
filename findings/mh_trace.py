#!/usr/bin/env python3
"""mh_trace.py: pairs of values whose features both left a marker on GitHub. Usage: mh_trace.py a|b"""
import collections, itertools, json, pathlib, re, sys
H = pathlib.Path(__file__).resolve().parent
x = sys.argv[1]
if x == 'a':
    import mh_gen as M
else:
    import mh_gen2 as M
src = (H / 'mh_cmp.py').read_text()
ev = eval(re.search(r'ev = (\{.*?\})\n', src).group(1))
rows = json.load(open(H / f'mh_rows_mh-{x}.json'))
seen = collections.defaultdict(set)
every = set()
for p in sorted((H.parent / 'out').glob(f'mh-{x}[0-9]/gh.json')):
    for k, v in json.load(open(p))['jobs'].items():
        n = int(re.match(r'w(\d+)', k).group(1))
        every.add(n)
        seen[n] |= {m.split('.')[0] for m in v['markers']}
U = M.universe()
got = set()
for n in every:
    r = rows[n]
    L = [(f, r[f]) for f in M.NAMES if M.live(r, f) and (r[f] == 'none' or f not in ev or ev[f] in seen[n]) and 'p1' in seen[n]]
    got |= set(itertools.combinations(L, 2))
print(x, 'rows', len(every), 'pairs with a trace on GitHub:', len(got & U), 'of', len(U), round(100 * len(got & U) / len(U), 1), '%')
