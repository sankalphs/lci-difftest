"""Print the markers of a fixture per side (gh, windows, linux) that match a key regex, as a table.

  python findings/wo_marks.py <fixture> [key-regex]
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(fx, side):
    p = os.path.join(ROOT, 'out', fx, side + '.json')
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding='utf-8', errors='replace'))
    m = {}
    for j in (d.get('jobs') or {}).values():
        m.update(j.get('markers') or {})
    return m


def main(fx, pat='.'):
    kp = re.compile(pat)
    s = {side: load(fx, side) for side in ('gh', 'windows', 'linux')}
    keys = sorted(k for k in set().union(*s.values()) if kp.search(k))
    for k in keys:
        g, w, l = (s[x].get(k) for x in ('gh', 'windows', 'linux'))
        flag = '' if ((w is None or w == g) and (l is None or l == g)) else '  <-- DIFF'
        print(f'{k:36} gh={g!s:14} win={w!s:14} linux={l!s:14}{flag}')


if __name__ == '__main__':
    main(*sys.argv[1:])
