"""NU: more lci modes for a published fixture, compared with the harness run (out/<fx>/linux.json, itself compared with GitHub by pn_cmp.py).
   python3 findings/nu_modes.py <fixture> [iso] [cache] [failed]     (source findings/nu_env.sh first)
iso: --isolate --parallel 3 --no-cache.  cache: default mode twice in one clone (run 2 against run 1), then --failed (run 3 against run 2)."""
import collections, glob, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nu_cmp as N
P = N.P
sys.path.insert(0, P.ROOT + '/harness')
import difftest as D, linux_host as L
LCI = os.environ.get('LCI', 'lci')


def clone(fx, mode):
    m, env = D.meta(fx), L.clean_env()
    w = os.path.join(env['DIFFTEST_WORK'], f'{mode}-{fx}-{int(time.time())}')
    subprocess.run(['git', 'clone', '-q', '--branch', m['branch'], D.URL, w], check=True, env=env)
    g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env)
    g('branch', '--unset-upstream')
    g('update-ref', '-d', 'refs/remotes/origin/' + m['branch'])
    return w, env


def run(w, env, *a):
    t = time.time()
    p = subprocess.run([LCI, 'run', '--json', '--os-policy', 'strict', *a], cwd=w, env=env, capture_output=True, text=True, timeout=1500)
    try:
        e = json.loads(p.stdout)
        r = e.get('result') or {}
        ld = r['log_dir']
        print(' '.join(a), 'exit', p.returncode, 'ok', r.get('ok'), round(time.time() - t), 's', json.dumps(e.get('error'))[:300], flush=True)
        return side(ld)
    except Exception as x:
        print('NO RESULT', a, p.returncode, repr(x), p.stdout[-1500:], p.stderr[-3000:])
        return {}


def side(ld):
    d = json.load(open(ld + '/result.json'))
    res = {}
    for job in d['jobs']:
        for i, leg in enumerate(job.get('legs') or [{'status': job['status'], 'reason': job.get('reason', ''), 'steps': []}]):
            st, m = [], []
            for s in leg.get('steps') or []:
                st.append((s.get('name') or '', s.get('conclusion') or s.get('status')))
                p = os.path.join(ld, s.get('log') or '')
                if s.get('log') and os.path.isfile(p):
                    m += P.lines(open(p, encoding='utf-8', errors='replace').read(), False)
            res[job['key'] + '#' + str(leg.get('index', i))] = {'c': leg.get('status'), 'why': leg.get('reason', ''), 'steps': st, 'm': m, 'outputs': leg.get('outputs') or job.get('outputs'),
                                                               'cached': 'cached' in (leg.get('reason') or '') or bool(leg.get('cached_from'))}
    return res


def cmp(a, b, what, known=lambda *q: False):
    n = 0
    c = collections.Counter('cached' if v['cached'] else v['c'] for v in b.values())
    out = []
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k), b.get(k)
        if x is None or y is None:
            out.append((k, 'only in ' + ('second' if x is None else 'first'), (x or y)['c'], (x or y)['why']))
            continue
        if x['c'] != y['c']:
            out.append((k, 'status', x['c'] + ' ' + x['why'], y['c'] + ' ' + y['why']))
        if y['cached'] or x['cached']:
            continue
        if x['steps'] != y['steps']:
            q = next((i for i in range(max(len(x['steps']), len(y['steps']))) if x['steps'][i:i + 1] != y['steps'][i:i + 1]))
            out.append((k, 'step', x['steps'][q:q + 1], y['steps'][q:q + 1]))
        X, Y = sorted((p, P.js(v)) for p, v in x['m']), sorted((p, P.js(v)) for p, v in y['m'])
        n += len(X)
        for z in [z for z in X if z not in Y]:
            w = next((t for t in Y if t[0] == z[0] and t not in X), None)
            q = P.jdiff(z[1], w[1]) if w else None
            out.append((k, 'marker ' + z[0], str(q[1] if q else z[1])[:500], str(q[2] if q else w and w[1])[:500]))
        for z in [z for z in Y if z not in X and z[0] not in dict(X)]:
            out.append((k, 'marker+ ' + z[0], None, z[1][:300]))
    print('==', what, dict(c), n, 'values,', len(out), 'differences', flush=True)
    for o in out[:60]:
        print('  *', *o[:2], '\n      A', o[2], '\n      B', o[3])


if __name__ == '__main__':
    fx, modes = sys.argv[1], sys.argv[2:] or ['iso', 'cache', 'failed']
    ref = side(max(glob.glob(json.load(open(D.out_dir(fx) + '/linux.json'))['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)[:-12])
    if 'iso' in modes:
        w, env = clone(fx, 'iso')
        cmp(ref, run(w, env, '--isolate', '--parallel', '3', '--no-cache'), 'harness / isolate')
    if 'cache' in modes:
        w, env = clone(fx, 'cache')
        r1 = run(w, env, '--parallel', '3')
        cmp(ref, r1, 'harness / default mode run 1')
        r2 = run(w, env, '--parallel', '3')
        cmp(r1, r2, 'run 1 / run 2 with the cache')
        if 'failed' in modes:
            r3 = run(w, env, '--parallel', '3', '--failed')
            cmp(r2, r3, 'run 2 / --failed')
