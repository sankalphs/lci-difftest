"""Cluster disagreements of sweep-<seed>.json. clusters.py <seed> mut|path fa|fr [exclude regex]
fa: lci accepts, oracle refuses. fr: lci refuses, oracle accepts. Known oracle gaps (YAML tags, merge keys, typed keys) are left out."""
import sys, json, re, collections
from pxlib import *
s, by, d = sys.argv[1:4]
D = json.load(open(f'{PX}/sweep-{s}.json')); L, O = D['L'], D['O']
NOISE = re.compile(r'raw\.indexOf|Unexpected tag|merge|as a !!|Infinity\}|1e999' + ('|' + sys.argv[4] if len(sys.argv) > 4 else ''))
def nm(m):
    m = re.sub(r"\w\.yml \(Line: \d+, Col: \d+\): |\(column \d+\)|config.\w+: act-case/action.yml:\d+: ", '', m or '').split(' | ')[0]
    return re.sub(r"cannot unmarshal !!str .*? into", 'cannot unmarshal !!str _ into', re.sub(r"'[^']*'|\d+", '_', m), flags=re.S)[:110]
g = collections.defaultdict(list)
for k in L:
    if L[k]['ok'] == (d == 'fa') and O[k]['ok'] != L[k]['ok']:
        _, p, m = k.split('|', 2)
        msg = O[k].get('msg') if d == 'fa' else L[k].get('msg')
        if not NOISE.search(k + (msg or '')): g[(p if by == 'path' else m, nm(msg))].append(m if by == 'path' else p)
gg = collections.defaultdict(list)
for (a, msg), v in g.items(): gg[(tuple(sorted(set(v))), msg)].append(a)
print('=====', s, d, sum(map(len, g.values())))
hh = collections.defaultdict(list)
for (ps, msg), v in gg.items(): hh[msg].append((ps, v))
for msg, l in sorted(hh.items(), key=lambda x: -len(x[1])):
    print('*', msg)
    for ps, v in sorted(l, key=lambda x: -len(x[1])): print('    ', len(v), [a[:45] for a in v[:9]], 'at', len(ps), list(ps)[:9])
