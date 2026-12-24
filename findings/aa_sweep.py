#!/usr/bin/env python3
"""AA sweep (aa_sweep.py for batch 14; the stored results of the older build are those of LP, fallback: LC and LK): the stored corpus with a new lci build against an older build and against GitHub (Linux only).

aa_sweep.py run <iso|s> <seconds> [fx...]  go on where $LC_WORK/new-<mode>/ stops. A fixture whose result is not the stored one of
                                           the older build runs again with the older build and once more with the new one.
aa_sweep.py show <iso|s> [fx...]           the fixtures where new and old differ
aa_sweep.py pair <args...> -- <fx>...      new and old with these lci arguments, prints both against GitHub
Env: LC_WORK (own folder, ends with /aa; has gh/ of LC), LCI (new), LCI_OLD (older), LP_BASE (folder with lp/new-iso and lp/new-s of the older build).
Uses the safety filter and the comparison of lc_sweep.py and lk_sweep.py.
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, threading, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lk_sweep as K  # noqa: E402
C, W, ROOT = K.C, K.W, K.ROOT
BASE = os.environ.get('LP_BASE', '')
_env = K.env_of
NEAR = [(9, r'background:|wait-all:|\bwait:|\bcancel:|parallel:'), (8, r'uses: *["\']?\./\.github/workflows|workflow_call'), (8, r'submodule'), (7, r'add-matcher|problemMatcher'),
        (6, r'actions/cache|upload-artifact|download-artifact'), (6, r'GIT_|git push|hooks|pre-push|git (tag|commit|config)'), (5, r'\.netrc|\.npmrc|\.gitconfig|\$HOME|~/'),
        (6, r'run-name|continue-on-error'), (5, r'uses: *["\']?(\./|actions/checkout)[^\n]*\n(.|\n)*\.git\b'), (4, r'add-mask|fromJSON|toJSON'), (4, r'container:|services:'), (3, r'RUNNER_TEMP|runner\.temp|TMPDIR|/tmp'), (3, r'setup-(node|python|go|java|dotnet)'), (2, r'using: *["\']?(node|docker)')]


def wipe(p):
    q = os.path.realpath(p)
    if not q.startswith(W + '/w/') or not W.endswith('/dt/aa'):
        raise RuntimeError('not mine: ' + q)
    if os.path.lexists(p):
        for r, ds, _ in os.walk(q):
            if r.endswith('/rustup') and os.path.islink(r + '/toolchains'):
                os.unlink(r + '/toolchains')
            if r.count('/') - q.count('/') > 2:
                ds[:] = []
        subprocess.run(['chmod', '-R', 'u+rwX', q], capture_output=True)
        shutil.rmtree(q, ignore_errors=True)


def env_of(rd):
    e = _env(rd)
    os.makedirs(rd + '/cargo', exist_ok=True)
    e['CARGO_HOME'] = rd + '/cargo'
    e['XDG_CACHE_HOME'] = rd + '/home/.cache'
    for k in [x for x in e if x in ('LP_BASE', 'LCI_NEW', 'CLAUDECODE', 'AI_AGENT') or x.startswith('AWS_')]:
        e.pop(k)
    return e


K.wipe, K.env_of = wipe, env_of
_l = K.lci1


def lci1(fx, w, rd, *a, **k):  # the private folder of #1055 is not a difference
    t = json.dumps(_l(fx, w, rd, *a, **k))
    for x, y in ((r'RUN/tmp/lci-u\d+/lci-(slots/[0-9a-f]+/w|ws-\w+)/' + re.escape(fx), 'WS'), (r'RUN/tmp/lci-u\d+/lci-temp-\d+', 'TEMP'), (r'RUN/tmp/lci-temp-\d+', 'TEMP'), (r'RUN/tmp/lci-u\d+/lci-\w+', 'TMPD')):
        t = re.sub(x, y, t)
    return json.loads(t)


K.lci1 = lci1


def key(fx, gh, r):
    """What is compared between the builds: rows against GitHub, plus the result itself."""
    o = dict(K.rows(fx, gh, r))
    o = {k: re.sub(r'(TEMP|TMPD|WS)\b', 'P', v) for k, v in o.items()}
    for g in r.get('gaps') or []:
        o['gap|' + g[:120]] = g
    o['exit'] = str(r['exit'])
    return o


def delta(a, b):
    return {k: [a.get(k), b.get(k)] for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}


def stored(fx, mode):
    p = BASE + '/lp/new-' + mode + '/' + fx + '.json'
    return (json.load(open(p)).get('new') or {}).get('r') or {} if os.path.exists(p) else {}


def go(fx, v, modes, exe):
    os.environ['LCI'] = exe
    return K.fixture(fx, v, modes)


def order():
    ix, o = json.load(open(ROOT + '/findings/lc_index.json')), []
    for fx in {f[:-5] for f in os.listdir(BASE + '/lp/new-iso')} | {f[:-5] for f in os.listdir(BASE + '/lp/new-s')}:
        t, d = '', ROOT + '/fixtures/' + fx
        for r, _, fs in os.walk(d):
            for f in fs:
                p = r + '/' + f
                if f.endswith(('.yml', '.yaml', '.sh', '.js', '.json')) and not os.path.islink(p) and os.path.getsize(p) < 200000:
                    t += open(p, errors='replace').read()
        s = sum(n for n, x in NEAR if re.search(x, t))
        o.append((-s, fx))
    return [fx for s, fx in sorted(o)], ix


lock = threading.Lock()


def one(fx, v, mode):
    modes = ['s1', 's2'] if mode == 's' else ['isolate']
    new, old = os.environ['LCI_NEW'], os.environ['LCI_OLD']
    out = {'fx': fx}
    a = K.fixture(fx, v, modes)
    if a.get('skip'):
        return {'fx': fx, 'skip': a['skip']}
    gh = json.load(open(W + '/gh/' + fx + '.json')) if os.path.exists(W + '/gh/' + fx + '.json') else C.github(fx, v.get('runs') or [])
    st = stored(fx, mode)
    A = {m: key(fx, gh, a['r'][m]) for m in modes}
    B = {m: key(fx, gh, st[m]) if m in st else {} for m in modes}
    d = {m: delta(B[m], A[m]) for m in modes}
    out.update(s=[a['r'][m]['s'] for m in modes], new=a, first=d)
    if any(d.values()):
        b = K.fixture(fx, v, ['old' + m for m in modes]) if mode != 's' else olds(fx, v)
        c = K.fixture(fx, v, modes)
        if b.get('skip') or c.get('skip'):
            out['again'] = b.get('skip') or c.get('skip')
            return out
        g = lambda o, m: o['r'].get('old' + m) or o['r'].get(m)
        B2 = {m: key(fx, gh, g(b, m)) for m in modes}
        C2 = {m: key(fx, gh, c['r'][m]) for m in modes}
        # a difference counts when both runs of the new build have it and the older build does not
        out['old'] = b
        out['d'] = {m: {k: x for k, x in delta(B2[m], A[m]).items() if delta(B2[m], C2[m]).get(k) == x} for m in modes}
        out['w'] = {m: [sorted(set(x['r'].get('warnings') or []) if 'r' in x else set(g(x, m).get('warnings') or [])) for x in (b, a)] for m in modes}
    return out


def olds(fx, v):
    """s1 and s2 of the older build in one clone."""
    r = subprocess.run([sys.executable, os.path.abspath(__file__), '_s', fx], env=dict(os.environ, LCI=os.environ['LCI_OLD']), capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else {'skip': r.stderr[-300:]}


def run(mode, secs, names):
    od, ix = order()
    md = W + '/new-' + mode
    os.makedirs(md, exist_ok=True)
    done = {f[:-5] for f in os.listdir(md)}
    todo = names or [n for n in od if n not in done and n in ix]
    end, it, cv, busy = time.time() + secs, iter(list(enumerate(todo))), threading.Condition(), [0, False]

    def worker():
        while time.time() < end:
            with lock:
                i, fx = next(it, (None, None))
            if fx is None:
                return
            with cv:
                cv.wait_for(lambda: not busy[1]); busy[0] += 1
            try:
                o = one(fx, ix.get(fx) or {}, mode)
            except Exception as e:
                o = {'fx': fx, 'skip': repr(e)[:300]}
            json.dump(o, open(md + '/' + fx + '.tmp', 'w')); os.rename(md + '/' + fx + '.tmp', md + '/' + fx + '.json')
            n = sum(map(len, o.get('d', {}).values()))
            print(time.strftime('%H:%M:%S'), '%d/%d' % (i, len(todo)), fx, o.get('s'), o.get('skip') or o.get('again') or ('DIFF %d' % n if n else ''), flush=True)
            with cv:
                busy[0] -= 1; cv.notify_all()
                if not busy[1] and i % 5 == 0 and K.du(W + '/tools') > 350:
                    busy[1] = True
                    cv.wait_for(lambda: busy[0] == 0)
                    q = os.path.realpath(W + '/tools')
                    if q.endswith('/dt/aa/tools'):
                        with K.slot(), K.slot():
                            subprocess.run(['chmod', '-R', 'u+rwX', q], capture_output=True)
                            shutil.rmtree(q, ignore_errors=True); os.makedirs(q)
                    busy[1] = False; cv.notify_all()
            if i % 10 == 0 and K.du(W) > 900:
                print('DISK', K.du(W), flush=True); os._exit(3)
    n = int(os.environ.get('LK_JOBS', '2'))
    with cf.ThreadPoolExecutor(n) as ex:
        [f.result() for f in [ex.submit(worker) for _ in range(n)]]


def show(mode, names):
    n = {'all': 0, 'skip': 0, 'same': 0, 'flaky': 0, 'diff': 0}
    for f in sorted(os.listdir(W + '/new-' + mode)):
        if not f.endswith('.json') or names and f[:-5] not in names:
            continue
        o = json.load(open(W + '/new-' + mode + '/' + f)); n['all'] += 1
        if o.get('skip'):
            n['skip'] += 1; continue
        d = {m: x for m, x in (o.get('d') or {}).items() if x}
        if not d:
            n['same' if not any(o['first'].values()) else 'flaky'] += 1
            continue
        n['diff'] += 1
        print('##', o['fx'])
        for m, x in d.items():
            for k, (a, b) in x.items():
                print('   ', m, k[:140], '\n        old:', (a or '-')[:260], '\n        new:', (b or '-')[:260])
    print(n)


if __name__ == '__main__':
    os.makedirs(W + '/tools', exist_ok=True)
    c = sys.argv[1]
    if c == 'run':
        os.environ['LCI_NEW'] = os.environ['LCI']
        run(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
    elif c == 'show':
        show(sys.argv[2], sys.argv[3:])
    elif c == '_s':
        v = json.load(open(ROOT + '/findings/lc_index.json')).get(sys.argv[2]) or {}
        print(json.dumps(K.fixture(sys.argv[2], v, ['s1', 's2'])))
    elif c == 'pair':
        i = sys.argv.index('--')
        K.ARGS['isolate'] = sys.argv[2:i]
        ix = json.load(open(ROOT + '/findings/lc_index.json'))
        for fx in sys.argv[i + 1:]:
            v = ix.get(fx) or {}
            gh = C.github(fx, v.get('runs') or [])
            for m in ('oldisolate', 'isolate'):
                o = K.fixture(fx, v, [m])
                r = (o['r'] or {}).get(m)
                print('##', fx, m, o.get('skip') or (r['s'], r['exit'], r.get('warnings'), r.get('gaps')))
                for a, b in (K.rows(fx, gh, r).items() if r else ()):
                    print('    ', a[:200], '|', b[:300])
