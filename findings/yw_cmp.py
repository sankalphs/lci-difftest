"""YW compare: markers per case id across GitHub/windows/linux (gh.json vs windows.json/linux.json).

python findings/yw_cmp.py <fixture> [ignore-regex]
Prints one line per case where any side differs: id | expr | gh-ubuntu | lci-linux | gh-windows | lci-windows.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx = sys.argv[1]
ign = re.compile(sys.argv[2]) if len(sys.argv) > 2 else None
d = os.path.join(ROOT, 'out', fx)
cases = json.load(open(os.path.join(ROOT, 'findings', 'yw_cases.json'), encoding='utf-8'))


def load(fn):
    try:
        r = json.load(open(os.path.join(d, fn), encoding='utf-8'))
    except FileNotFoundError:
        return {}, {}
    lin, win = {}, {}
    for leg, j in r['jobs'].items():
        tgt = win if 'windows' in leg else lin
        tgt.update(j.get('markers') or {})
    return lin, win


gl, gw = load('gh.json')
ll, _ = load('linux.json')
_, lw = load('windows.json')
keys = sorted(set(gl) | set(gw) | set(ll) | set(lw))
n = 0
for k in keys:
    if ign and ign.search(k):
        continue
    v = [gl.get(k), ll.get(k), gw.get(k), lw.get(k)]
    if v[0] == v[1] and v[2] == v[3]:
        continue
    n += 1
    e = cases.get(k.split('.')[0], ['', '', ''])[2]
    print(f'{k} | {e} | ghU={v[0]!r} lciL={v[1]!r} | ghW={v[2]!r} lciW={v[3]!r}')
print('differing', n, 'of', len(keys))
