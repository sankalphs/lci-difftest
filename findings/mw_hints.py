#!/usr/bin/env python3
"""mw_hints.py <clone> [run dir]  runs each printed `lci logs ...` hint of the last run (result.json) and checks that it shows the log of the failed step (last output line and the error)."""
import glob, json, os, shlex, subprocess, sys
import mw_run as M
w = sys.argv[1]; e = M.env(); d = sorted(glob.glob(w + '/.git/lci/runs/*/result.json'))[-1]; r = json.load(open(d)); ok = bad = 0
for j in r['jobs']:
    for l in j.get('legs') or []:
        for s in l.get('steps') or []:
            if s['conclusion'] != 'failure' and s.get('outcome') != 'failure': continue
            h = ['lci', 'logs', j['key'], '--leg', str(l['index']), '--step', str(s['number']), '--run', r['run_id'], '--tail', '0']
            p = M.run(w, e, h[1:]); o = p.stdout + p.stderr
            if p.returncode or (s['error'] and s['error'].split('\n')[0][:200] not in o) or not o.strip(): bad += 1; print('BAD', shlex.join(h), p.returncode, '| error:', s['error'][:200], '| out:', o[-300:])
            else: ok += 1
for f in r['failures']:
    if not f['hint'].startswith('lci logs'): print('NOLOGS', f['job'], f['hint'][:200]); continue
    p = M.run(w, e, shlex.split(f['hint'])[1:]); print('hint', p.returncode, f['hint'], '|', (p.stdout + p.stderr)[-80:].replace('\n', '~'))
print('failed steps ok', ok, 'bad', bad)
