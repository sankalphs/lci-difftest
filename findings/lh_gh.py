#!/usr/bin/env python3
"""LH: print the GitHub result of fixtures: lh_gh.py <fixture>... (conclusion, exit codes, failed steps, markers)."""
import json, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for f in sys.argv[1:]:
    g = json.load(open('%s/out/%s/gh.json' % (R, f))); print(f, g['runs'][0]['url'] if g['runs'] else '')
    for j, v in sorted(g['jobs'].items()):
        print('  ', j, v['conclusion'], v['exit_codes'] or '', [s[0][:40] for s in v['steps'] if s[1] == 'failure'] or '', ' '.join('%s=%s' % (k, x[:200]) for k, x in v['markers'].items()))
