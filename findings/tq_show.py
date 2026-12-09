#!/usr/bin/env python3
"""TQ: short view of a main (or base) result: exit, error, gaps, job conclusions, and the report diffs.

Usage (from D:\\Coding\\lci-difftest): python findings/tq_show.py [--out tq-main] [--side windows|linux] [--jobs] <fx>...
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[1:]
OUT, SIDES, JOBS = 'tq-main', ('windows', 'linux'), False
if '--out' in argv:
    i = argv.index('--out'); OUT = argv[i + 1]; del argv[i:i + 2]
if '--side' in argv:
    i = argv.index('--side'); SIDES = (argv[i + 1],); del argv[i:i + 2]
if '--jobs' in argv:
    JOBS = True; argv.remove('--jobs')


def diffs(path, side):
    res, cur = [], None
    if not os.path.exists(path):
        return ['(no report)']
    for line in open(path, encoding='utf-8'):
        if line.startswith('## '):
            cur = line[3:].split()[0]
            continue
        if cur == side and line.startswith('- '):
            res.append(line.rstrip()[:260])
    return res


for fx in argv:
    d = os.path.join(ROOT, 'out', OUT, fx)
    for side in SIDES:
        p = os.path.join(d, side + '.json')
        if not os.path.exists(p):
            continue
        r = json.load(open(p, encoding='utf-8'))
        e = r.get('error')
        print(f'== {fx} {side} exit={r.get("exit")} error={(e.get("code"), e.get("message", "")[:240]) if isinstance(e, dict) else e}')
        print('   gaps:', [(g.get('id'), g.get('reason')) for g in r.get('gaps') or []])
        if JOBS:
            for k, j in r['jobs'].items():
                print('   job', k, j.get('conclusion'), j.get('reason'), {m: v for m, v in (j.get('markers') or {}).items()})
        for x in diffs(os.path.join(d, 'report.md'), side):
            print('  ', x)
