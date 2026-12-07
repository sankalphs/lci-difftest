"""Per job: GitHub/lci conclusion, marker counts, number of differing markers. python ys_chk.py <fixture>"""
import json, sys
fx = sys.argv[1]
base = f'D:/Coding/lci-difftest/out/{fx}/'
gh = json.load(open(base + 'gh.json'))['jobs']
for side, os_ in (('windows', 'windows-latest'), ('linux', 'ubuntu-latest')):
    lc = json.load(open(base + side + '.json'))['jobs']
    for name in sorted(gh):
        if '(' in name and os_ not in name:
            continue
        g, l = gh[name], lc.get(name) or {}
        gm, lm = g.get('markers') or {}, l.get('markers') or {}
        nd = sum(1 for k in set(gm) | set(lm) if gm.get(k) != lm.get(k))
        print(f'{side:7} {name:45} gh={g["conclusion"]:8} lci={str(l.get("conclusion")):8} gm={len(gm):3} lm={len(lm):3} diff={nd}')
