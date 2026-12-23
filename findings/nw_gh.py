#!/usr/bin/env python3
"""NW: print the GitHub result of fixtures from out/<fx>/gh.json."""
import json, os, sys
for fx in sys.argv[1:]:
    p = 'out/%s/gh.json' % fx
    if not os.path.exists(p):
        print('==', fx, 'no gh.json yet'); continue
    g = json.load(open(p)); print('==', fx, [r.get('html_url') or r.get('id') for r in g['runs']])
    for k, v in g['jobs'].items():
        print('   %-22s %-8s %s %s %s' % (k.split('/', 1)[1], v['conclusion'], v['markers'], v['exit_codes'], v['url'].split('/')[-1]))
