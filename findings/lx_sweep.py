#!/usr/bin/env python3
"""LX sweep: the stored corpus with lci started by uid 1000, against GitHub and against the results of root (Linux only).

lx_sweep.py run <iso|s|hosted> <seconds> [fx...]  as the user; go on where $LC_WORK/new-<mode>/ stops. LX_DOCKER=1: the fixtures with docker, 0: the others
lx_sweep.py root <iso|s|hosted> <fx>...           the same as root (own LC_WORK), to repeat the ones that differ
lx_sweep.py cmp <iso|s|hosted> [fx...]            rows of the user next to the rows of root (stored or repeated)
Start it with lx_env.sh, which gives a clean environment. Env: LC_WORK, LCI, LK_JOBS, LXU (folder of the user), LX_BASE (lc/res and lk/modes of root).
"""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, threading, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lk_sweep as K  # noqa: E402
C, W, ROOT = K.C, K.W, K.ROOT
XU = os.environ['LXU']
PASS = ('PATH', 'LANG', 'SHELL', 'USER', 'LOGNAME', 'JAVA_HOME', 'JAVA_TOOL_OPTIONS', 'HTTPS_PROXY', 'https_proxy', 'NO_PROXY', 'no_proxy', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS',
        'CURL_CA_BUNDLE', 'REQUESTS_CA_BUNDLE', 'PIP_CERT', 'GIT_SSL_CAINFO', 'UV_NATIVE_TLS')
MODES = {'iso': ['isolate'], 's': ['s1', 's2'], 'hosted': ['hosted']}


def wipe(p):
    q = os.path.realpath(p)
    if not q.startswith(W + '/w/') or not (W.endswith(('/lxu/st', '/lxu/st2')) or W.endswith('/dt/lx')):
        raise RuntimeError('not mine: ' + q)
    if os.path.lexists(p):
        for r, ds, fs in os.walk(q):  # give the folders back to us first, never through a link
            for d in ds:
                if not os.path.islink(r + '/' + d):
                    try:
                        os.chmod(r + '/' + d, 0o700)
                    except OSError:
                        pass
        shutil.rmtree(q, ignore_errors=True)


def env_of(rd):
    for d in ('home', 'tmp', 'xdg', 'cargo', 'rustup'):
        os.makedirs(rd + '/' + d, exist_ok=True)
    e = {k: os.environ[k] for k in PASS if k in os.environ}
    e.update(HOME=rd + '/home', TMPDIR=rd + '/tmp', XDG_CACHE_HOME=rd + '/xdg', LCI_TOOL_CACHE=W + '/tools', RUSTUP_HOME=rd + '/rustup', CARGO_HOME=rd + '/cargo', GRADLE_USER_HOME=rd + '/home/.gradle')
    with open(rd + '/home/.gitconfig', 'w') as f:
        f.write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n')
    if e.get('JAVA_TOOL_OPTIONS'):
        e['JAVA_TOOL_OPTIONS'] += ' -Duser.home=' + rd + '/home'
    return e


def clone(fx, w, sha, env):
    b = 'fx/' + fx
    m = XU + '/mirror.git'
    have = subprocess.run(['git', '-c', 'safe.directory=*', '-C', m, 'rev-parse', '-q', '--verify', 'refs/heads/' + b], capture_output=True, text=True, env=env).stdout.strip()
    src = 'file://' + m if have and (not sha or have.startswith(sha)) else C.URL
    subprocess.run(['git', '-c', 'safe.directory=*', 'clone', '-q', '--single-branch', '--branch', b, src, w], check=True, env=env, capture_output=True, timeout=100)
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=env, capture_output=True, text=True).stdout.strip()
    g('remote', 'set-url', 'origin', C.URL)
    if sha and not g('rev-parse', 'HEAD').startswith(sha):
        raise RuntimeError('branch moved')
    if 'LX_ALL' not in os.environ:
        why = wide(w) if 'LX_WIDE' in os.environ else C.scan(w)[0]
        if why:
            raise RuntimeError('filter: ' + '; '.join(why[:3]))
    g('branch', '--unset-upstream')
    g('update-ref', '-d', 'refs/remotes/origin/' + b)
    skip = [l.split(' ', 1)[0] for l in g('log', '--first-parent', '--format=%H %s').split('\n')[1:] if '[skip ci]' in l or '[ci skip]' in l]
    if skip:
        g('update-ref', 'refs/remotes/origin/' + b, skip[0])


NOT = re.compile(r'^(docker|size or time|git config|network|large|no workflow|no Linux job|image|lci_args|no branch|no push run)')
HARD = re.compile(r'\bsudo\b|pkill|killall|kill +(-\w+ +)?-1\b|fork|ulimit|rm -rf? +/( |$|\*)|\blci +(push|post|update|uninstall|cache|tools)|/usr/local/bin/|docker|container:|services:|swapoff|mise|rust-cache|cargo-install|junit|hugo|mdbook|markdownlint', re.M)


def wide(d):
    """Reasons that stay for an unprivileged user: the rest of the filter of LC protects a host where steps run as root."""
    why = [x for x in C.scan(d)[0] if NOT.match(x)]
    for r, ds, fs in os.walk(d):
        ds[:] = [x for x in ds if x != '.git']
        for f in fs:
            q = os.path.join(r, f)
            if not os.path.islink(q) and os.path.getsize(q) < 400000:
                m = HARD.search(open(q, errors='replace').read())
                if m:
                    why.append('hard: ' + m.group(0))
    return why


def left_dirs(rd):
    """What stays in the private temp folder after the run (names only)."""
    try:
        return sorted(re.sub(r'\d{4,}', 'N', x) for x in os.listdir(rd + '/tmp'))[:20]
    except OSError as e:
        return [repr(e)]


_l = K.lci1


def lci1(fx, w, rd, *a, **k):
    o = _l(fx, w, rd, *a, **k)
    o['tmpleft'] = left_dirs(rd)
    return o


K.wipe, K.env_of, K.clone, K.lci1 = wipe, env_of, clone, lci1
if os.getuid():
    K.hosted_ok = lambda w: None  # the user cannot change /opt/hostedtoolcache


def rows(fx, gh, r):
    o = {k: re.sub(r'RUN/tmp/lci-u\d+/\S+|\b(TEMP|TMPD|WS)\b', 'P', v) for k, v in K.rows(fx, gh, r).items()}
    o = {re.sub(r'RUN/tmp/lci-temp-\d+|\bTEMP\b', 'P', re.sub(r'\d{12,}', 'N', k)): re.sub(r'\d{12,}', 'N', v) for k, v in o.items()}
    for g in (r.get('gaps') or []) if len(r.get('gaps') or []) < 10 else []:  # LC kept only ten of them
        if 'os-mismatch' not in g:
            o['gap|' + g[:120]] = g
    o['exit'] = str(r['exit'])
    return o


def run(mode, secs, names):
    ix = json.load(open(ROOT + '/findings/lc_index.json'))
    md = W + '/new-' + ('wide-' if 'LX_WIDE' in os.environ else '') + mode
    os.makedirs(md, exist_ok=True)
    done = {f[:-5] for f in os.listdir(md)}
    dk = os.environ.get('LX_DOCKER') == '1'
    base = [l.strip() for l in open(XU + ('/wide' if 'LX_WIDE' in os.environ else '/order'))]
    todo = names or [n for n in base if n not in done and n in ix and ('LX_WIDE' in os.environ or ('docker' in ix[n].get('tools', [])) == dk)]
    end, lock, it = time.time() + secs, threading.Lock(), iter(list(enumerate(todo)))
    cv, busy = threading.Condition(), [0, False]

    def worker():
        while time.time() < end:
            with lock:
                i, fx = next(it, (None, None))
            if fx is None:
                return
            with cv:
                cv.wait_for(lambda: not busy[1]); busy[0] += 1
            try:
                o = K.fixture(fx, ix.get(fx) or {}, MODES[mode])
            except Exception as e:
                o = {'fx': fx, 'skip': repr(e)[:300]}
            json.dump(o, open(md + '/' + fx + '.tmp', 'w')); os.rename(md + '/' + fx + '.tmp', md + '/' + fx + '.json')
            print(time.strftime('%H:%M:%S'), '%d/%d' % (i, len(todo)), fx, [x['s'] for x in o.get('r', {}).values()], o.get('skip') or o.get('nohosted') or '', flush=True)
            with cv:
                busy[0] -= 1; cv.notify_all()
                if not busy[1] and i % 5 == 0 and K.du(W + '/tools') > 450:
                    busy[1] = True
                    cv.wait_for(lambda: busy[0] == 0)
                    q = os.path.realpath(W + '/tools')
                    if q.startswith(os.path.realpath(XU) + '/') or q.endswith('/dt/lx/tools'):
                        for r, ds, _ in os.walk(q):
                            for d in ds:
                                if not os.path.islink(r + '/' + d):
                                    os.chmod(r + '/' + d, 0o700)
                        shutil.rmtree(q, ignore_errors=True); os.makedirs(q)
                    busy[1] = False; cv.notify_all()
            if i % 20 == 0 and K.du(W) > 1100:
                print('DISK', K.du(W), flush=True); os._exit(3)
    n = int(os.environ.get('LK_JOBS', '2'))
    with cf.ThreadPoolExecutor(n) as ex:
        [f.result() for f in [ex.submit(worker) for _ in range(n)]]


def cmp(mode, names):
    B = os.environ['LX_BASE']
    n = {}
    ix = json.load(open(ROOT + '/findings/lc_index.json'))
    wd = 'wide-' if 'LX_WIDE' in os.environ else ''
    for f in sorted(os.listdir(XU + os.environ.get('LX_ST', '/st') + '/new-' + wd + mode)):
        fx = f[:-5]
        if not f.endswith('.json') or names and fx not in names:
            continue
        o = json.load(open(XU + os.environ.get('LX_ST', '/st') + '/new-' + wd + mode + '/' + f))
        if o.get('skip'):
            n['skip'] = n.get('skip', 0) + 1; print('SKIP', fx, o['skip'][:200]); continue
        if wd:  # no result of root for these: print against GitHub
            gh = json.load(open(XU + '/st/gh/' + f))
            for m, r in o['r'].items():
                u = {k: v for k, v in rows(fx, gh, r).items() if not k.startswith('ann')}
                n['match' if len(u) == 1 else 'differs'] = n.get('match' if len(u) == 1 else 'differs', 0) + 1
                if len(u) > 1:
                    print('##', fx, m, 'exit', u.pop('exit'), 'left', o['r'][m].get('tmpleft'), 'issues', ix[fx].get('issues'))
                    for k, v in u.items():
                        print('   ', k[:110], '|', v[:260])
            continue
        gh = json.load(open(W + '/gh/' + f)) if os.path.exists(W + '/gh/' + f) else C.github(fx, ix[fx].get('runs') or [])
        own = W + '/new-' + mode + '/' + f
        if os.path.exists(own):
            st, src = json.load(open(own)).get('r') or {}, 'again'
        else:
            st, src = {}, 'stored'
            if os.path.exists(B + '/lk/modes/' + f):
                st = dict(json.load(open(B + '/lk/modes/' + f))['r'])
            if os.path.exists(B + '/lc/res/' + f):
                st['isolate'] = json.load(open(B + '/lc/res/' + f))
        for m, r in o['r'].items():
            if m not in st:
                n['no root'] = n.get('no root', 0) + 1; continue
            u, t = rows(fx, gh, r), rows(fx, gh, st[m])
            ks = [k for k in sorted(set(u) | set(t)) if u.get(k) != t.get(k)]
            c = 'match' if len(u) == 1 and not ks else 'same as root' if not ks else 'differs'
            n[c] = n.get(c, 0) + 1
            if ks:
                print('##', fx, m, src, 'user', len(u) - 1, 'root', len(t) - 1)
                for k in ks:
                    print('   ', k[:130], '\n        user:', (u.get(k) or '-')[:300], '\n        root:', (t.get(k) or '-')[:300])
    print(n)


if __name__ == '__main__':
    os.makedirs(W + '/tools', exist_ok=True); os.makedirs(W + '/w', exist_ok=True)
    c, m = sys.argv[1:3]
    if c in ('run', 'root'):
        run(m, int(sys.argv[3]) if c == 'run' else 10 ** 6, sys.argv[4 if c == 'run' else 3:])
    else:
        cmp(m, sys.argv[3:])
