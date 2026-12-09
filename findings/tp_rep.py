#!/usr/bin/env python3
"""TP: short per-fixture summary of main (and base) results against GitHub.

Usage: python findings/tp_rep.py [--tag T] <fx>...
Prints per side: lci version, lci error code, old diff count, main diff lines (remaining after the fix).
"""
import os, sys
sys.argv = [sys.argv[0]] + sys.argv[1:]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'findings'))
import tp_tool  # noqa: E402

args = sys.argv[1:]
tag = ''
if '--tag' in args:
    i = args.index('--tag')
    tag = '-' + args[i + 1]
    del args[i:i + 2]
for fx in args:
    old = tp_tool.report_diffs(os.path.join(ROOT, 'out', fx, 'report.md'))
    new = tp_tool.run_cmp('tp-main' + tag, fx) or {}
    for side in ('windows', 'linux'):
        n = new.get(side)
        if n is None:
            print(f'{fx} {side}: MISSING ({tp_tool.lci_err("tp-main" + tag, fx, side)})')
            continue
        print(f'{fx} {side}: ver={tp_tool.ver("tp-main" + tag, fx, side)} err={tp_tool.lci_err("tp-main" + tag, fx, side)} '
              f'old={len(old.get(side, []))} main={len(n)}{"  MATCH" if not n else ""}')
        for x in n:
            print('    ', x[:260])
