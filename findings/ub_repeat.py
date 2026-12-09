#!/usr/bin/env python3
"""UB: run one fixture N times with main (and --base) and count markers that differ from GitHub.

Usage: ub_repeat.py <fixture> <n> [--base]
"""
import collections, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, n = sys.argv[1], int(sys.argv[2])
base = ['--base'] if '--base' in sys.argv else []
out = 'ub-base' if base else 'ub-main'
g = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))
cnt = collections.Counter()
for i in range(n):
    subprocess.run([sys.executable, os.path.join(ROOT, 'findings', 'ub_tool.py')] + base + ['both', fx],
                   capture_output=True)
    for side in ('windows', 'linux'):
        p = os.path.join(ROOT, 'out', out, fx, side + '.json')
        if not os.path.exists(p):
            cnt[side + ':MISSING'] += 1
            continue
        loc = json.load(open(p, encoding='utf-8'))
        for k, lj in loc['jobs'].items():
            gj = g['jobs'].get(k)
            if not gj or gj['os'] != side:
                continue
            for m, gv in gj['markers'].items():
                if lj['markers'].get(m) != gv:
                    cnt[f'{side}:{m}'] += 1
print(out, fx, 'runs', n, dict(cnt))
