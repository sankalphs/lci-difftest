"""YW compare: GitHub gh.json of a fixture vs yw_pre.py per-file outputs (win/lin), by case id.

python findings/yw_cmp3.py <fixture> <win.json> <lin.json> <cases.json>
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, wj, lj, cj = sys.argv[1:5]
cases = json.load(open(os.path.join(ROOT, cj), encoding='utf-8'))
gh = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))


def gh_side(os_word):
    out = {}
    for leg, j in gh['jobs'].items():
        if os_word in leg:
            f = leg.split('/')[0]
            for k, v in (j.get('markers') or {}).items():
                out[(f, leg.split('/')[1].split(' ')[0], k)] = v
    return out


def pre_side(path, os_word):
    r = json.load(open(os.path.join(ROOT, path), encoding='utf-8'))
    out = {}
    for f, v in r.items():
        for leg, j in (v.get('jobs') or {}).items():
            if os_word in leg:
                for k, val in (j.get('markers') or {}).items():
                    out[(f, leg.split(' ')[0].split('/')[-1], k)] = val
    return out


n = 0
for osw, path in (('ubuntu', lj), ('windows', wj)):
    g, l = gh_side(osw), pre_side(path, osw)
    for key in sorted(set(g) | set(l)):
        if g.get(key) != l.get(key):
            n += 1
            cid = key[2].split('.')[0]
            print(osw, key, cases.get(cid, ''), '| gh=%r lci=%r' % (g.get(key), l.get(key)))
print('differing', n)
