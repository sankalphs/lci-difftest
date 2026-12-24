#!/usr/bin/env python3
"""Runs inside the container as dev: one lci run in ~/work/repo, normalized like harness/local.py.

inside.py OUT.json [lci run arguments...]      plan (what lci says before), run, result with markers
"""
import json, os, re, subprocess, sys
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
NORM = {'passed': 'success', 'ok': 'success', 'failed': 'failure'}
out, args = sys.argv[1], sys.argv[2:]
repo = os.path.join(os.environ.get('LO_BASE', '/home/dev/work'), 'repo')


def lci(*a, t=400):
    try:
        p = subprocess.run(['lci', *a], cwd=repo, capture_output=True, text=True, errors='replace', timeout=t, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 'timeout', '', ''


res = {'args': args, 'jobs': {}}
rc, o, e = lci('plan', '--json', *[a for a in args if a not in ('--no-cache',) and not a.startswith('--parallel')])
try:
    p = json.loads(o)
    res['plan'] = {'exit': rc, 'warnings': (p.get('warnings') or []) + ((p.get('result') or {}).get('warnings') or []), 'error': p.get('error')}
except ValueError:
    res['plan'] = {'exit': rc, 'text': (o + e)[-500:]}
rc, o, e = lci('run', '--json', *args)
res['exit'] = rc
res['stderr'] = e[-600:]
try:
    env = json.loads(o)
except ValueError:
    env = {'error': 'bad json ' + o[-500:]}
r = env.get('result') or {}
res['error'] = env.get('error')
d = r.get('log_dir') or ''
full = r
if os.path.exists(os.path.join(d, 'result.json')):
    full = json.load(open(os.path.join(d, 'result.json')))
for k in ('warnings', 'gaps', 'hints', 'parity', 'notes', 'unforwarded_env'):
    res[k] = r.get(k) or full.get(k)
res['env_warnings'] = env.get('warnings')
for job in full.get('jobs') or []:
    wf = job['key'].split('/')[0]
    legs = job.get('legs') or [job]
    for leg in legs:
        steps, marks, tail = [], {}, ''
        for st in leg.get('steps') or []:
            c = (st.get('conclusion') or st.get('status') or '').lower()
            steps.append([st.get('name'), NORM.get(c, c)])
            lp = os.path.join(d, st.get('log') or '')
            if st.get('log') and os.path.isfile(lp):
                t = open(lp, encoding='utf-8', errors='replace').read()
                marks.update(m.groups() for m in map(MARK.match, t.splitlines()) if m)
                if NORM.get(c, c) == 'failure':
                    tail = t[-500:]
        c = (leg.get('status') or '').lower()
        res['jobs'][wf + '/' + (leg.get('name') or job.get('name') or job.get('id'))] = {
            'conclusion': NORM.get(c, c), 'reason': leg.get('reason', ''), 'steps': steps, 'markers': marks, 'tail': tail}
json.dump(res, open(out, 'w'), indent=1)
