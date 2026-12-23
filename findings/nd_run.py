#!/usr/bin/env python3
"""ND rounds: nd_run.py local|cmp <fixture>... [-m S,I,R]   (publish and GitHub side: linux_host.py publish|gh)

One clone per mode; each runs commit A twice, then B (harmless edit), then C (edit that must turn a job red).
B and C come from difftest.json: {"B": {path: text | [old, new] | null}, "C": {...}}; no push.
Modes: S shared --no-cache, I --isolate --no-cache, R shared with the leg cache, .lci.yml reuse/task_cache and
--actions-cache persist, P --isolate --parallel 3 with the caches on. For R and P each commit also runs with --no-cache at C ("Cx").
Results: out/<fx>/nd-<mode>.json. cmp prints each job that differs from GitHub (A, A2, B) and the jobs of C.
Env: DT_HOME, DIFFTEST_WORK, LCI.
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
assert os.environ.get('DT_HOME') and os.environ.get('DIFFTEST_WORK')
import difftest as D, linux_host as L, local as M  # noqa: E402
MODES = {'S': ['--isolate=false', '--no-cache'], 'I': ['--isolate', '--no-cache'],
         'R': ['--isolate=false', '--actions-cache', 'persist'], 'P': ['--isolate', '--parallel', '3', '--actions-cache', 'persist']}


def edit(w, files):
    for p, t in files.items():
        q = os.path.join(w, p)
        if t is None:
            os.remove(q); continue
        os.makedirs(os.path.dirname(q), exist_ok=True)
        if isinstance(t, list):
            s = open(q).read(); assert t[0] in s, (p, t); t = s.replace(t[0], t[1])
        open(q, 'w').write(t)


def parse(p):
    try:
        env = json.loads(p.stdout)
    except Exception:
        return {'exit': p.returncode, 'error': p.stdout[-600:] + p.stderr[-600:], 'jobs': {}}
    r = env.get('result') or {}; ld = r.get('log_dir') or ''
    full = json.load(open(ld + '/result.json')) if ld and os.path.exists(ld + '/result.json') else r
    res = {'exit': p.returncode, 'log_dir': ld, 'jobs': {}, 'gaps': full.get('gaps', []), 'warnings': r.get('warnings') or [],
           'error': None if (env.get('error') or {}).get('code') in (None, 'run.job_failed') else env['error']}
    for job in full.get('jobs', []):
        wf = job['key'].split('/')[0]
        for leg in job.get('legs') or [dict(job, steps=[])]:
            marks, codes, steps = {}, [], []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), M.norm_status(st.get('conclusion') or st.get('status')), st.get('log')])
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
                    codes.append(st['exit_code'])
                lp = os.path.join(ld, st.get('log') or '-')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(M.markers_from(open(lp, errors='replace').read()))
            res['jobs'][wf + '/' + (leg.get('name') or job['id'])] = {'conclusion': M.norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'error': leg.get('error', ''), 'steps': steps, 'markers': marks, 'exit_codes': codes}
    return res


def local(n, mode):
    m, env, c = D.meta(n), L.clean_env(), D.cfg(n)
    w = os.path.join(env['DIFFTEST_WORK'], 'nd-%s-%s' % (n, mode), 'lci-difftest'); shutil.rmtree(os.path.dirname(w), ignore_errors=True)
    os.makedirs(os.path.dirname(w))
    g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, capture_output=True, text=True).stdout.strip()
    subprocess.run(['git', 'clone', '-q', '--branch', m['branch'], D.URL, w], check=True, env=env)
    g('checkout', '-q', '-B', m['branch'], m['sha']); g('branch', '--unset-upstream'); g('update-ref', '-d', 'refs/remotes/origin/' + m['branch'])
    out = {}
    def run(lab, extra=()):
        cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict'] + MODES[mode] + list(extra)
        try:
            p = subprocess.run(cmd, cwd=w, env=env, capture_output=True, text=True, errors='replace', timeout=900)
            out[lab] = parse(p)
        except subprocess.TimeoutExpired:
            out[lab] = {'exit': 'TIMEOUT', 'jobs': {}, 'error': 'timeout'}
        out[lab]['dirty'] = g('status', '--porcelain')
        print(n, mode, lab, 'exit', out[lab]['exit'], flush=True)
        g('reset', '-q', '--hard'); g('clean', '-fdq')
    run('A'); run('A2')
    for lab in 'BC':
        if c.get(lab):
            edit(w, c[lab]); g('add', '-A'); g('commit', '-qm', 'commit ' + lab); run(lab)
            if lab == 'C' and mode in 'RP':
                run('Cx', ['--no-cache'])
    json.dump(out, open(os.path.join(D.out_dir(n), 'nd-%s.json' % mode), 'w'), indent=1)


def pre(n, extra):  # one run of the unpublished folder: jobs, failed steps, markers
    env = L.clean_env(); w = os.path.join(env['DIFFTEST_WORK'], 'pre-' + n); shutil.rmtree(w, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, 'fixtures', n), w, symlinks=True)
    for a in (['init', '-q', '-b', 'fx/' + n], ['add', '-A'], ['commit', '-qm', 'x'], ['remote', 'add', 'origin', D.URL]):
        subprocess.run(['git', '-C', w, *a], check=True, env=env)
    r = parse(subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--no-cache', *extra], cwd=w, env=env, capture_output=True, text=True, errors='replace', timeout=580))
    print('exit', r['exit'], r['error'], [q['id'] for q in r.get('gaps') or []], r.get('log_dir'))
    for k, j in r['jobs'].items():
        print('%-8s %s %s %s' % (j['conclusion'], k, j['exit_codes'], j['error'][:200]))
        for q, v in j['markers'].items(): print('      %s=%s' % (q, v[:220]))
        for s in j['steps']:
            if s[1] == 'failure':
                print('    FAIL', s[0]); f = os.path.join(r['log_dir'], s[2] or '-')
                if os.path.isfile(f): print('\n'.join('      | ' + x[:200] for x in open(f, errors='replace').read().splitlines()[-9:]))


def diff(g, l, ign, steps=True):
    d = []
    for k in sorted(set(g) | set(l)):
        a, b = g.get(k), l.get(k)
        if not a or not b:
            d.append('%s: only %s (%s)' % (k, 'GitHub' if a else 'lci', (a or b)['conclusion'])); continue
        if a['conclusion'] != b['conclusion']:
            d.append('%s: conclusion %s | %s %s %s' % (k, a['conclusion'], b['conclusion'], b.get('reason', ''), b.get('error', '')))
        if 'cached' in b.get('reason', '') or 'cached' in a.get('reason', '') or 'duplicate' in b.get('reason', ''):
            continue
        f = lambda x: [s[:2] for s in x['steps'] if not D.SKIP_GH_STEPS.match(s[0] or '')]
        if f(a) != f(b):
            d.append('%s: steps\n     %s\n     %s' % (k, [x for x in f(a) if x not in f(b)], [x for x in f(b) if x not in f(a)]))
        if a['exit_codes'] != b['exit_codes']:
            d.append('%s: exit codes %s | %s' % (k, a['exit_codes'], b['exit_codes']))
        for q in sorted(set(a['markers']) | set(b['markers'])):
            if not any(re.search(x, q) for x in ign) and a['markers'].get(q) != b['markers'].get(q):
                d.append('%s: %s = %r | %r' % (k, q, a['markers'].get(q), b['markers'].get(q)))
    return d


def cmp(n, mode):
    f = os.path.join(D.out_dir(n), 'nd-%s.json' % mode)
    if not os.path.exists(f):
        return
    G = json.load(open(os.path.join(D.out_dir(n), 'gh.json'))); r = json.load(open(f)); ign = D.cfg(n).get('ignore_markers', [])
    for lab in r:
        x = r[lab]
        ref = r.get('Cx', G) if lab == 'C' else G
        ds = [] if lab == 'Cx' or (lab == 'C' and ref is G) else diff(ref['jobs'], x['jobs'], ign)
        ca = sum('cached' in j['reason'] or 'dupl' in j['reason'] for j in x['jobs'].values())
        print('== %s %s %s exit=%s jobs=%d cached=%d diffs=%d gaps=%s %s' % (n, mode, lab, x['exit'], len(x['jobs']), ca, len(ds), [q['id'] for q in x.get('gaps') or []], x['error'] or ''))
        for y in ds:
            print('   ' + y)
        if lab in ('C', 'Cx'):
            print('   red now:', [k for k, v in x['jobs'].items() if v['conclusion'] == 'failure' and (G['jobs'].get(k) or {}).get('conclusion') != 'failure'])
        if mode in 'RP' and '-w' in sys.argv:
            for y in x.get('warnings', []):
                if 'task cache' in str(y): print('   w:', y)


if __name__ == '__main__':
    if sys.argv[1] == 'pre':
        pre(sys.argv[2], sys.argv[3:]); sys.exit()
    a = [x for x in sys.argv[2:] if x != '-w']; ms = 'S,I,R'
    if '-m' in a:
        i = a.index('-m'); ms = a[i + 1]; del a[i:i + 2]
    for n in a:
        if sys.argv[1] == 'local':
            for q in ms.split(','):
                local(n, q)
        else:
            for q in 'SIRP':
                cmp(n, q)
