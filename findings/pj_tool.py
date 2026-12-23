#!/usr/bin/env python3
"""PJ driver: false greens from reuse (leg cache, task cache, duplicate legs, npm-ci reuse, --rerun/--failed).

A case is a base tree, a mutation and the lci runs around it. Each case runs in a new git repo with its own state:
  r1  lci run (reuse on) at the base tree, committed
  ctl the same again (only with -c): must be success:cached
  r2  after the mutation (committed unless commit=False): lci run (reuse on)
  r3  the same tree with --no-cache (the oracle)
A stale result = a leg that is cached or reused in r2 and has another status in r3.

usage: python3 findings/pj_tool.py [-c] [-k] [--lci <binary>] <case>...|all|list
       python3 findings/pj_tool.py export <case> <fixture>     write the mutated tree to fixtures/<fixture>
Cases are in findings/pj_cases.py. Env: DT_HOME, DIFFTEST_WORK (see harness/linux_host.py).
"""
import json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
sys.path.insert(0, os.path.join(ROOT, 'findings'))
import linux_host as H  # noqa: E402


def git(d, env, *a):
    return subprocess.run(['git', '-C', d] + list(a), env=env, check=True, capture_output=True, text=True).stdout


def put(d, files):
    """files: path -> text; None deletes; ('link', target) makes a symlink; ('x', text) an executable file."""
    for p, t in files.items():
        q = os.path.join(d, p)
        if os.path.lexists(q):
            shutil.rmtree(q) if os.path.isdir(q) and not os.path.islink(q) else os.remove(q)
        if t is None:
            continue
        os.makedirs(os.path.dirname(q), exist_ok=True)
        if isinstance(t, tuple) and t[0] == 'link':
            os.symlink(t[1], q)
            continue
        x = isinstance(t, tuple)
        with open(q, 'w', encoding='utf-8', newline='') as f:
            f.write(t[1] if x else t)
        os.chmod(q, 0o755 if x else 0o644)


def lci(d, env, *args, extra=None):
    cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--parallel', '1'] + list(args)
    p = subprocess.run(cmd, cwd=d, env=dict(env, **(extra or {})), capture_output=True, text=True, errors='replace')
    try:
        o = json.loads(p.stdout)
    except ValueError:
        return {'bad': (p.stdout[-600:] + p.stderr[-1200:]), 'exit': p.returncode, 'legs': {}}
    r = o.get('result') or {}
    full = r
    rj = os.path.join(r.get('log_dir') or '', 'result.json')
    if os.path.isfile(rj):
        full = json.load(open(rj, encoding='utf-8'))
    legs = {}
    for j in full.get('jobs', []):
        for i, l in enumerate(j.get('legs') or [{'status': j.get('status'), 'reason': j.get('reason')}]):
            legs[f"{j['key']}#{i}"] = {'name': l.get('name'), 'st': l.get('status'), 'why': l.get('reason') or '', 'err': (l.get('error') or '')[:200]}
    return {'exit': p.returncode, 'ok': r.get('ok'), 'legs': legs, 'off': (r.get('cache') or {}).get('off'), 'error': o.get('error'),
            'reused': [x.get('kind') for x in full.get('reused') or []], 'log_dir': r.get('log_dir'),
            'warn': [w for w in (r.get('warnings') or []) if 'cache' in w or 'reuse' in w]}


def show(tag, r):
    print(f"  {tag}: exit={r['exit']} ok={r.get('ok')} off={r.get('off') or ''} "
          + ' '.join(f"{k.split('/', 1)[1]}={v['st']}{'(' + v['why'] + ')' if v['why'] else ''}" for k, v in r['legs'].items())
          + (' reused=' + ','.join(r['reused']) if r.get('reused') else ''))
    for w in r.get('warn', []):
        print('     ', w[:260])
    for k, v in r['legs'].items():
        if v['st'] == 'failure' and v['err']:
            print('     ', k, v['err'][:200])
    if r.get('bad') or (r.get('error') or {}).get('code', 'run.job_failed') != 'run.job_failed':
        print('     ', str(r.get('bad') or r.get('error'))[:900])


def make(case, env, name):
    base = os.path.join(env['DIFFTEST_WORK'], 'case')
    d = os.path.join(base, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    git(d, env, 'init', '-q', '-b', 'main')
    git(d, env, 'remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
    put(d, case['base'])
    git(d, env, 'add', '-A')
    git(d, env, 'commit', '-qm', 'base')
    return d


def mutate(case, d, env):
    m = case.get('mut')
    if callable(m):
        m(d, env)
    elif m:
        put(d, m)
    if case.get('commit', True) and m:
        git(d, env, 'add', '-A')
        git(d, env, 'commit', '-q', '--allow-empty', '-m', 'mutation')


def run(name, case, env, ctl, keep):
    print(f"== {name}: {case.get('what', '')}", flush=True)
    d = make(case, env, name)
    args, a1, a2 = case.get('args', []), case.get('a1', []), case.get('a2', [])
    r1 = lci(d, env, *args, *a1, extra=case.get('env1'))
    show('r1', r1)
    if ctl:
        show('ctl', lci(d, env, *args, *a1, extra=case.get('env1')))
    mutate(case, d, env)
    r2 = lci(d, env, *args, *a2, extra=case.get('env2'))
    show('r2', r2)
    r3 = lci(d, env, *args, *case.get('a3', a2), '--no-cache', extra=case.get('env2'))
    show('r3', r3)
    stale = [k for k, v in r2['legs'].items() if v['st'] != r3['legs'].get(k, {}).get('st')]
    print('  ' + ('STALE ' + ' '.join(stale) if stale else 'same'), flush=True)
    if not keep:
        shutil.rmtree(d, ignore_errors=True)


if __name__ == '__main__':
    import pj_cases as C
    a = sys.argv[1:]
    if a[:1] == ['export']:
        c, fx = C.CASES[a[1]], os.path.join(ROOT, 'fixtures', a[2])
        assert os.path.basename(fx).startswith('pj-')
        shutil.rmtree(fx, ignore_errors=True)
        put(fx, c['base'])
        put(fx, c['mut'])
        sys.exit()
    ctl, keep = '-c' in a, '-k' in a
    if '--lci' in a:
        i = a.index('--lci')
        os.environ['LCI'] = a[i + 1]
        del a[i:i + 2]
    names = [x for x in a if not x.startswith('-')]
    if names == ['list']:
        print('\n'.join(f"{k}: {v.get('what', '')}" for k, v in C.CASES.items()))
        sys.exit()
    env = H.clean_env()
    for n in (C.CASES if names == ['all'] else names):
        run(n, C.CASES[n], env, ctl, keep)
