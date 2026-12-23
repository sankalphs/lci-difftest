#!/usr/bin/env python3
"""NN: run lci on a published fixture in several modes and compare with out/<fixture>/gh.json.

nn_local.py [--modes shared,iso,iso2] [--sh '<cmd run in the clone before lci>'] [--args '<lci args>'] [--local] <fixture>...
iso2 runs --isolate a second time in the same clone (a reused slot). Every run has its own TMPDIR.
"""
import argparse, json, os, re, shlex, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import linux_host as L  # noqa: E402
import difftest as D  # noqa: E402
import local as R  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--modes', default='shared,iso,iso2')
ap.add_argument('--sh', default='')
ap.add_argument('--args', default='')
ap.add_argument('--timeout', type=int, default=540)
ap.add_argument('names', nargs='+')
a = ap.parse_args()
env = L.clean_env()
base = env['DIFFTEST_WORK']
for n in a.names:
    m = D.meta(n)
    od = D.out_dir(n)
    ghj = json.load(open(od + '/gh.json')) if os.path.exists(od + '/gh.json') else None
    clones = {}
    for mode in a.modes.split(','):
        kind = 'iso' if mode.startswith('iso') else mode
        w = os.path.join(base, 'nn', n, kind)
        tmp = os.path.join(base, 'nntmp', n, kind)
        if kind not in clones:
            for d in (w, tmp):
                if os.path.realpath(d).startswith('/tmp/claude-0/s/282390512478/scratchpad/dt/nn/') and os.path.exists(d):
                    shutil.rmtree(d)
            os.makedirs(tmp)
            subprocess.run(['git', 'clone', '-q', '--branch', m['branch'], D.URL, w], check=True, env=env)
            subprocess.run(['git', '-C', w, 'checkout', '-q', '-B', m['branch'], m['sha']], check=True, env=env)
            ref = 'refs/remotes/origin/' + m['branch']
            if m.get('before'):
                subprocess.run(['git', '-C', w, 'update-ref', ref, m['before']], check=True, env=env)
            else:
                subprocess.run(['git', '-C', w, 'branch', '-q', '--unset-upstream'], check=True, env=env)
                subprocess.run(['git', '-C', w, 'update-ref', '-d', ref], check=True, env=env)
            if a.sh:
                subprocess.run(['bash', '-ec', a.sh], cwd=w, check=True, env=env)
            clones[kind] = 1
        cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--no-cache'] + (['--isolate'] if kind == 'iso' else []) + shlex.split(a.args)
        try:
            p = subprocess.run(cmd, cwd=w, capture_output=True, text=True, errors='replace', env=dict(env, TMPDIR=tmp), timeout=a.timeout)
        except subprocess.TimeoutExpired:
            print(n, mode, 'TIMEOUT'); continue
        try:
            r = json.loads(p.stdout)
        except ValueError:
            print(n, mode, 'bad json', p.stdout[-300:], p.stderr[-600:]); continue
        res = r.get('result') or {}
        full = json.load(open(res['log_dir'] + '/result.json')) if res.get('log_dir') else {}
        jobs = {}
        for j in full.get('jobs', []):
            wf = j['key'].split('/')[0]
            for leg in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j.get('status'), 'reason': j.get('reason')}]:
                marks, steps = {}, []
                for st in leg.get('steps') or []:
                    steps.append([st.get('name'), R.norm_status(st.get('conclusion') or st.get('status'))])
                    lp = os.path.join(res['log_dir'], st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        marks.update(R.markers_from(open(lp, errors='replace').read()))
                jobs[wf + '/' + leg.get('name', j['id'])] = dict(c=R.norm_status(leg.get('status')), r=leg.get('reason') or '', m=marks, s=steps)
        json.dump({'jobs': jobs, 'log_dir': res.get('log_dir'), 'warnings': res.get('warnings'), 'error': r.get('error'), 'gaps': full.get('gaps')},
                  open('%s/nn-%s.json' % (od, mode), 'w'), indent=1)
        print('==', n, mode, 'exit', p.returncode, res.get('log_dir'))
        if r.get('error') and r['error'].get('code') != 'run.job_failed':
            print('  error', json.dumps(r['error'])[:500])
        for x in res.get('warnings') or []:
            print('  warn:', x[:260])
        if ghj is None:
            for k, j in jobs.items():
                print('  ', k, j['c'], j['r'], str(j['m'])[:1500])
            continue
        g = ghj['jobs']
        for k in sorted(set(g) | set(jobs)):
            if k not in g or k not in jobs:
                print('   only in', 'lci' if k in jobs else 'GitHub', k, (jobs.get(k) or {}).get('c') or g[k]['conclusion']); continue
            if g[k]['conclusion'] != jobs[k]['c']:
                print('   CONCLUSION', k, 'gh', g[k]['conclusion'], 'lci', jobs[k]['c'], jobs[k]['r'])
            gs = [s for s in g[k]['steps'] if not D.SKIP_GH_STEPS.match(s[0])]
            ls = [s for s in jobs[k]['s'] if not D.SKIP_GH_STEPS.match(s[0] or '')]
            if [s[1] for s in gs] != [s[1] for s in ls]:
                print('   STEPS', k, [(x[0][:60], x[1], y[1]) for x, y in zip(gs, ls) if x[1] != y[1]], len(gs), len(ls))
            for q in sorted(set(g[k]['markers']) | set(jobs[k]['m'])):
                x, y = g[k]['markers'].get(q), jobs[k]['m'].get(q)
                if x != y:
                    print('   MARK', k, q, '\n        gh ', repr(x)[:700], '\n        lci', repr(y)[:700])
