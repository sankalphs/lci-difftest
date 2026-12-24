#!/usr/bin/env python3
"""LR: run lci on states of a fixture in one clone. lr_local.py [opts] <fixture-a> [<fixture-b>...]

One clone (single branch) of the first fixture; each next fixture becomes a new commit with its files.
--modes m1,m2     one mode or one per state: shared iso hosted, with +cache (leg cache on), +pN (--parallel N)
--sh CMD          runs in the clone before the first lci run (with the developer's environment); --sh2 before each later state
--slow            keep the clone and TMPDIR afterwards
Environment: DT_HOME, DIFFTEST_WORK, TMPDIR, LCI as for harness/linux_host.py.
Compares every state with out/<fixture>/gh.json: job conclusions and DIFF:: markers.
"""
import argparse, json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import linux_host as L, difftest as D, local as R  # noqa: E402,E401
ap = argparse.ArgumentParser()
ap.add_argument('--modes', default='iso'); ap.add_argument('--sh', default=''); ap.add_argument('--sh2', default='')
ap.add_argument('--args', default=''); ap.add_argument('--keep', action='store_true'); ap.add_argument('--tag', default='x')
ap.add_argument('--timeout', type=int, default=560); ap.add_argument('--logs', default=''); ap.add_argument('names', nargs='+')
a = ap.parse_args()
env = L.clean_env()
w = os.path.join(env['DIFFTEST_WORK'], 'lr', a.tag, 'repo')
tmp = os.path.join(env['TMPDIR'], a.tag)
root = os.path.realpath(os.environ['DT_HOME'] + '/..')
def rm(d):
    if os.path.exists(d) and os.path.realpath(d).startswith(root + '/'):
        subprocess.run(['chmod', '-R', 'u+rwX', d]); shutil.rmtree(d)
rm(w); rm(tmp); os.makedirs(tmp)
env['TMPDIR'] = tmp
g = lambda *x: subprocess.run(['git', '-C', w, *x], check=True, env=env, capture_output=True, text=True).stdout.strip()
modes = a.modes.split(',')
for i, n in enumerate(a.names):
    m = D.meta(n)
    if i == 0:
        os.makedirs(os.path.dirname(w), exist_ok=True)
        subprocess.run(['git', 'clone', '-q', '--single-branch', '--no-tags', '-b', m['branch'], D.URL, w], check=True, env=env)
        g('checkout', '-q', '-B', m['branch'], m['sha'])
        subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], capture_output=True, env=env)
        g('update-ref', '-d', 'refs/remotes/origin/' + m['branch'])
    elif n != a.names[i - 1]:
        g('fetch', '-q', '--no-tags', D.URL, m['branch'])
        g('rm', '-rq', '--cached', '.'); g('checkout', '-q', 'FETCH_HEAD', '--', '.'); g('commit', '-qm', 'fixture ' + n)
    sh = a.sh if i == 0 else a.sh2
    if sh:
        p = subprocess.run(['bash', '-c', sh], cwd=w, env=env, capture_output=True, text=True); print('  sh:', p.returncode, (p.stdout + p.stderr)[-600:])
    mode = modes[min(i, len(modes) - 1)]
    cmd = [os.environ.get('LCI', 'lci'), 'run', '--json'] + ([] if '+cache' in mode else ['--no-cache'])
    cmd += {'iso': ['--isolate'], 'hosted': ['--hosted'], 'shared': []}[mode.split('+')[0]]
    for q in mode.split('+')[1:]:
        if q[0] == 'p': cmd += ['--parallel', q[1:]]
    cmd += a.args.split()
    p = subprocess.run(cmd, cwd=w, capture_output=True, text=True, errors='replace', env=env, timeout=a.timeout)
    try: r = json.loads(p.stdout)
    except ValueError: print(n, mode, 'bad json', p.stdout[-300:], p.stderr[-600:]); continue
    res = r.get('result') or {}; ld = res.get('log_dir') or ''
    full = json.load(open(ld + '/result.json')) if ld else {}
    ghf = os.path.join(D.out_dir(n), 'gh.json'); gh = json.load(open(ghf)) if os.path.exists(ghf) else {'jobs': {}}
    print('==', n, mode, 'exit', p.returncode, 'GitHub', gh.get('run_url') or gh.get('urls') or '')
    if r.get('error') and r['error'].get('code') != 'run.job_failed': print('  error', json.dumps(r['error'])[:400])
    for x in res.get('warnings') or []: print('  warn:', x[:300])
    for x in full.get('gaps') or []: print('  gap:', json.dumps(x)[:200])
    for j in full.get('jobs', []):
        wf = j['key'].split('/')[0]
        for leg in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j.get('status'), 'reason': j.get('reason')}]:
            marks = {}; k = wf + '/' + leg.get('name', j['id'])
            for st in leg.get('steps') or []:
                lp = os.path.join(ld, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp): marks.update(R.markers_from(open(lp, errors='replace').read()))
            gj = gh['jobs'].get(k) or {}; c = R.norm_status(leg.get('status'))
            print('  %-8s %-28s lci %s %s | GitHub %s' % ('OK' if c == gj.get('conclusion') else 'DIFFERS', k, c, leg.get('reason') or '', gj.get('conclusion')))
            for x in sorted(set(marks) | set(gj.get('markers') or {})):
                if marks.get(x) != (gj.get('markers') or {}).get(x): print('       %s: lci=%r GitHub=%r' % (x, (marks.get(x) or '')[:300], ((gj.get('markers') or {}).get(x) or '')[:300]))
    if a.logs:
        for q in a.logs.split(','):
            d = os.path.join(ld, *q.split(':')[:1]); f = os.path.join(d, q.split(':')[1] + '.log'); print('--', q); print(open(f, errors='replace').read()[-3000:] if os.path.exists(f) else os.listdir(d))
if not a.keep: rm(w); rm(tmp)
