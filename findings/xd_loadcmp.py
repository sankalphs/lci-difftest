"""Compare xd-load<N> per file: GitHub (files-gh.json) vs lci (files-run.json / files-plan.json).

  python findings/xd_loadcmp.py xd-load1      prints only rows that differ, then a count
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1]
od = os.path.join(ROOT, 'out', name)
cases = json.load(open(os.path.join(ROOT, 'findings', 'xd_cases.json'), encoding='utf-8'))
gh = json.load(open(os.path.join(od, 'files-gh.json'), encoding='utf-8'))
run_p = os.path.join(od, 'files-run.json')
lc = json.load(open(run_p if os.path.exists(run_p) else os.path.join(od, 'files-plan.json'), encoding='utf-8'))
ghk = {}
for k, v in gh.items():
    ghk[os.path.basename(k).removesuffix('.yml')] = v
same = 0
for f, l in sorted(lc.items()):
    c = f.removesuffix('.yml')
    g = ghk.get(c)
    if g is None:
        gs = 'NO RUN'
    elif not g['jobs']:
        gs = 'refused'
    else:
        gs = 'ran ' + str(g.get('markers', {}).get(c, '<none>'))
    if l.get('code') == 'config.workflow_invalid':
        ls = 'refused'
    elif l.get('markers') is not None and l.get('jobs'):
        ls = 'ran ' + str(l['markers'].get(c, '<none>'))
    else:
        ls = 'ran?' if l.get('exit') in (0, 1) else f"exit {l.get('exit')} {l.get('code')}"
    if gs == ls:
        same += 1
        continue
    print(f"{c}\t{cases[c][1]!r}\tGH: {gs}\tLCI: {ls}\t{l.get('error', '')[:120]}")
print('same', same, 'of', len(lc))
