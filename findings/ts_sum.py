#!/usr/bin/env python3
"""TS: GitHub SCRUB:: summary hex (out/<fx>/gh-*.log, via ui_lci.gh_side) vs every <step>-summary.md under a runs dir.

  python findings/ts_sum.py <fx> <windows|linux> <runs-dir> [case-prefix]
"""
import glob, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_lci  # noqa: E402

fx, side, runs = sys.argv[1:4]
pre = sys.argv[4] if len(sys.argv) > 4 else ''
gh = ui_lci.gh_side(fx).get(side, {})
have = set()
for f in glob.glob(os.path.join(runs, '*', '**', '*-summary.md'), recursive=True):
    have.add(open(f, 'rb').read()[:200].hex())
for case, hx in sorted(gh.items()):
    if case.startswith(pre) and hx != 'NONE' and not case.startswith('#'):
        print(side, case, 'MATCH' if hx in have else 'DIFF ' + hx[:80])
