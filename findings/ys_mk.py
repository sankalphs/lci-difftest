"""Print GitHub vs lci markers side by side for one job: python ys_mk.py <fixture> <side> <jobsubstr> [markerprefix]"""
import json, sys
fx, side, job = sys.argv[1:4]
pre = sys.argv[4] if len(sys.argv) > 4 else ''
base = f'D:/Coding/lci-difftest/out/{fx}/'
gh = json.load(open(base + 'gh.json'))['jobs']
lc = json.load(open(base + side + '.json'))['jobs']
os_ = 'ubuntu-latest' if side == 'linux' else 'windows-latest'
for name in sorted(set(gh) | set(lc)):
    if job not in name or (os_ not in name and '(' in name):
        continue
    g = (gh.get(name) or {}).get('markers', {}) or {}
    l = (lc.get(name) or {}).get('markers', {}) or {}
    print('##', name, 'gh:', (gh.get(name) or {}).get('conclusion'), 'lci:', (lc.get(name) or {}).get('conclusion'))
    for k in sorted(set(g) | set(l)):
        if not k.startswith(pre):
            continue
        gv, lv = g.get(k), l.get(k)
        print(('   ' if gv == lv else ' X ') + k, '|', gv, '|', lv)
