#!/usr/bin/env python3
"""Print marker and conclusion diffs between gh.json and <side>.json for one fixture.
Usage: python findings/yh_cmp.py <fixture> <windows|linux> [job-substring]"""
import json, os, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, side = sys.argv[1], sys.argv[2]
sub = sys.argv[3] if len(sys.argv) > 3 else ''
d = os.path.join(root, 'out', name)
gh = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
lo = json.load(open(os.path.join(d, side + '.json'), encoding='utf-8'))
osn = 'linux' if side == 'linux' else 'windows'
for k, g in sorted(gh['jobs'].items()):
    if g['os'] != osn or sub not in k:
        continue
    l = lo['jobs'].get(k)
    if not l:
        print(k, 'missing in lci')
        continue
    if g['conclusion'] != l['conclusion']:
        print(k, 'conclusion', g['conclusion'], l['conclusion'])
    for m in sorted(set(g['markers']) | set(l['markers'])):
        a, b = g['markers'].get(m), l['markers'].get(m)
        if a != b:
            print(f'{k} | {m}: gh={a!r} lci={b!r}')
