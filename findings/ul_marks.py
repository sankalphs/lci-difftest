"""Print the DIFF markers of a fixture side by side: gh / windows / linux.
Usage: python findings/ul_marks.py <fixture> [key-regex]"""
import json, re, sys

name = sys.argv[1]
pat = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None


def marks(side):
    d = json.load(open(f'out/{name}/{side}.json', encoding='utf-8'))
    res = {}
    for jk, j in d['jobs'].items():
        os_ = 'win' if 'windows' in jk else 'lin'
        for k, v in (j.get('markers') or {}).items():
            res[(os_, k)] = v
    return res


g, w, l = marks('gh'), marks('windows'), marks('linux')
keys = sorted(set(g) | set(w) | set(l))
for k in keys:
    if pat and not pat.search(k[1]):
        continue
    local = w if k[0] == 'win' else l
    gv, lv = g.get(k), local.get(k)
    flag = '  ' if gv == lv else '!!'
    print(f'{flag} {k[0]} {k[1]}: gh={gv!r} lci={lv!r}')
