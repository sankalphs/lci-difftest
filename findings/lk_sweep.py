#!/usr/bin/env python3
"""LK sweep: the stored corpus in the default mode (twice in one clone) and with --hosted, against GitHub and the isolate results of LC.

lk_sweep.py run <seconds> [fx...]   go on where it stopped (state: $LC_WORK/modes/<fx>.json), or run the named fixtures again
lk_sweep.py one <mode> <fx>...      mode: isolate | s1 | s2 | hosted | old...; prints the differences from GitHub, no state
lk_sweep.py cmp [fx...]             compare all stored results offline: $LC_WORK/cmp.json
Env: LC_WORK (own scratch folder with gh/, res/ and runs.json of LC), LCI, LCI_OLD, LK_JOBS (lci at a time, default 2).
The safety filter and the comparison are those of lc_sweep.py. Linux only.
"""
import collections, fcntl, json, os, re, shutil, signal, subprocess, sys, threading, time
import concurrent.futures as cf
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lc_sweep as C  # noqa: E402
W, ROOT, D, H, L = C.W, C.ROOT, C.D, C.H, C.L
LIMIT = 120
ARGS = {'isolate': ['--isolate', '--parallel', '2'], 's1': [], 's2': [], 'hosted': ['--hosted']}
SLOW = {'mk-min-workers', 'mk-rerun2', 'mk-min-keepcache'}
TOOLS = {'node': {'20.18.1', '20.20.2', '24.24.0'}, 'go': {'1.23.12'}}


def wipe(p):
    q = os.path.realpath(p)
    if not q.startswith(W + '/w/') or not W.endswith('/dt/lk'):
        raise RuntimeError('not mine: ' + q)
    if os.path.lexists(p):
        for r in (q, q + '/a', q + '/isolate', q + '/hosted'):
            if os.path.islink(r + '/rustup/toolchains'):
                os.unlink(r + '/rustup/toolchains')
        subprocess.run(['chmod', '-R', 'u+rwX', q], capture_output=True)
        shutil.rmtree(q, ignore_errors=True)


def leftovers(rd):
    """Stop processes that a run left: only those whose environment names the folder of this run."""
    n, tag = 0, (rd + '/').encode()
    for p in os.listdir('/proc'):
        if p.isdigit() and int(p) != os.getpid():
            try:
                if tag in open(f'/proc/{p}/environ', 'rb').read():
                    os.kill(int(p), signal.SIGKILL); n += 1
            except OSError:
                pass
    return n


def hosted_ok(w):
    """--hosted installs into /opt/hostedtoolcache: only literal versions that are there."""
    t = ''
    for r, ds, fs in os.walk(w):
        if '.git' in ds:
            ds.remove('.git')
        for f in fs:
            if f.endswith(('.yml', '.yaml', '.sh', 'Makefile', '.py', '.js', '.json', '.toml')) and not os.path.islink(os.path.join(r, f)):
                t += open(os.path.join(r, f), encoding='utf-8', errors='replace').read() + '\n'
    if re.search(r'setup-(python|uv|bun|deno|java|dotnet)|\bpip3?\b|\buvx?\b|\bbunx?\b|\bdeno\b', t):
        return 'python, uv, bun or deno'
    for k in ('node', 'go'):
        n = len(re.findall(r'uses:[^\n]*setup-%s@' % k, t))
        if n:
            v = re.findall(r'\b%s-version["\']?: *["\']?([^\s"\',}#]*)' % k, t)
            if '%s-version-file' % k in t or len(v) < n or set(v) - TOOLS[k]:
                return k + ' version'
    return None


def tc():
    return sorted(os.path.join(r[len(C.H.CACHE) * 0:], x) for r in ('/opt/hostedtoolcache', '/opt/hostedtoolcache/node', '/opt/hostedtoolcache/go', '/opt/hostedtoolcache/python', '/opt/hostedtoolcache/_lci') if os.path.isdir(r) for x in os.listdir(r))


def env_of(rd):
    home, tmp = rd + '/home', rd + '/tmp'
    os.makedirs(home, exist_ok=True), os.makedirs(tmp, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not H.SCRUB.search(k) and k not in ('LC_WORK', 'LCI_OLD', 'LK_JOBS', 'DT_HOME', 'DIFFTEST_WORK', 'LCI', 'OLDPWD', 'KEEP') and not k.startswith('CLAUDE')}
    os.makedirs(rd + '/rustup', exist_ok=True)
    if not os.path.lexists(rd + '/rustup/toolchains'):  # the default toolchain under a name of its own: an install of `stable` must not reach the one of the user
        os.makedirs(rd + '/rustup/toolchains')
        os.symlink(os.path.expanduser('~/.rustup/toolchains/stable-x86_64-unknown-linux-gnu'), rd + '/rustup/toolchains/host')
        with open(rd + '/rustup/settings.toml', 'w') as f:
            f.write('version = "12"\ndefault_toolchain = "host"\nprofile = "minimal"\n')
    env['RUSTUP_HOME'] = rd + '/rustup'
    env.update(HOME=home, TMPDIR=tmp, LANG='C.UTF-8', LCI_TOOL_CACHE=W + '/tools', GRADLE_USER_HOME=home + '/.gradle')
    with open(home + '/.gitconfig', 'w') as f:
        f.write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n')
    if env.get('JAVA_TOOL_OPTIONS'):
        env['JAVA_TOOL_OPTIONS'] += ' -Duser.home=' + home
    return env


def clone(fx, w, sha, env):
    b = 'fx/' + fx
    subprocess.run(['git', 'clone', '-q', '--single-branch', '--branch', b, C.URL, w], check=True, env=env, capture_output=True, timeout=100)
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=env, capture_output=True, text=True).stdout.strip()
    if sha and not g('rev-parse', 'HEAD').startswith(sha):
        raise RuntimeError('branch moved')
    why = C.scan(w)[0]
    if why:
        raise RuntimeError('filter: ' + '; '.join(why[:3]))
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], capture_output=True, env=env)
    g('update-ref', '-d', 'refs/remotes/origin/' + b)
    skip = [l.split(' ', 1)[0] for l in g('log', '--first-parent', '--format=%H %s').split('\n')[1:] if '[skip ci]' in l or '[ci skip]' in l]
    if skip:
        g('update-ref', 'refs/remotes/origin/' + b, skip[0])


def snap(w, env):
    def g(*a):
        r = subprocess.run(['git', '-C', w] + list(a), env=dict(env, GIT_OPTIONAL_LOCKS='0'), capture_output=True)
        return (r.stdout if r.returncode == 0 else b'ERR ' + r.stderr).decode('utf-8', 'replace').strip('\n')
    rd = lambda p: open(w + '/.git/' + p, errors='replace').read() if os.path.isfile(w + '/.git/' + p) else None
    st = g('status', '--porcelain=v1', '--ignored', '-uall').split('\n')
    return {'head': rd('HEAD'), 'refs': g('for-each-ref', '--format=%(refname) %(objectname)'), 'index': g('ls-files', '-s'), 'config': rd('config'), 'stash': g('stash', 'list'),
            'hooks': sorted(x for x in (os.listdir(w + '/.git/hooks') if os.path.isdir(w + '/.git/hooks') else []) if not x.endswith('.sample')), 'exclude': rd('info/exclude'), 'shallow': rd('shallow'),
            'gitdir': sorted(os.listdir(w + '/.git')) if os.path.isdir(w + '/.git') else None,
            'tracked': [x for x in st if x and x[:2] not in ('??', '!!')][:40], 'untracked': [x[3:] for x in st if x[:2] == '??'][:40], 'ignored': [x[3:] for x in st if x[:2] == '!!'][:40]}


def changed(a, b):
    o = {}
    for k in a:
        if a[k] != b[k]:
            if k in ('refs', 'index', 'config'):
                x, y = (a[k] or '').split('\n'), (b[k] or '').split('\n')
                o[k] = {'-': [v for v in x if v not in y][:8], '+': [v for v in y if v not in x][:8]}
            elif isinstance(b[k], list) and isinstance(a[k], list):
                o[k] = {'-': [v for v in a[k] if v not in b[k]][:20], '+': [v for v in b[k] if v not in a[k]][:20]}
            else:
                o[k] = [a[k], b[k]]
    return o


class slot:
    """One of two locks: at most two lci of this child at a time, also with runs by hand."""
    def __enter__(self):
        while True:
            for i in '01':
                self.f = open(W + '/slot' + i, 'w')
                try:
                    return fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    self.f.close()
            time.sleep(0.1)

    def __exit__(self, *a):
        self.f.close()


def lci(*a, **k):
    with slot():
        return lci1(*a, **k)


def lci1(fx, w, rd, env, args, exe=None, limit=LIMIT):
    exe = exe or os.environ.get('LCI', 'lci')
    t0 = time.time()
    with open(rd + '/out', 'wb') as so, open(rd + '/err', 'wb') as se:
        p = subprocess.Popen(['nice', '-n', '10', exe, 'run', '--json', '--os-policy', 'strict', '--no-cache'] + args, cwd=w, env=env, stdin=subprocess.DEVNULL, stdout=so, stderr=se, start_new_session=True)
        try:
            p.wait(limit)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(15)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL); p.wait()
    res = {'exit': p.returncode, 's': round(time.time() - t0, 1), 'err': None, 'jobs': [], 'gaps': []}
    if res['s'] >= limit:
        res['err'] = 'TIMEOUT'
    try:
        j = json.load(open(rd + '/out', encoding='utf-8', errors='replace'))
        if j.get('error') and j['error'].get('code') != 'run.job_failed' and not res['err']:
            res['err'] = json.dumps(j['error'])[:600]
        r = j.get('result') or {}
        ld = r.get('log_dir') or ''
        full = json.load(open(ld + '/result.json', encoding='utf-8')) if ld and os.path.exists(ld + '/result.json') else r
        res['keys'] = sorted(set(r) | set(full))
        res['warnings'] = [str(x)[:400] for x in (r.get('warnings') or full.get('warnings') or [])][:20]
        res['notes'] = sorted({str(n)[:300] for x in full.get('shimmed') or [] for n in (x.get('notes') or []) + [x.get('warning')] if n})
        res['workspace'] = full.get('workspace')
        res['gaps'] = [str(x)[:200] for x in full.get('gaps') or []][:20]
        res['invalid'] = [[os.path.basename(x['file']), x['message'][:200]] for x in full.get('invalid_workflows') or []]
        ann = collections.defaultdict(list)
        for a in full.get('annotations') or []:
            ann[a['job'], a['leg']].append([a['level'], a['message'], a.get('title') or '', a.get('file') or '', (a.get('line') or 0) if a.get('file') else 0])
        for x in full.get('jobs') or []:
            wf = x['key'].split('/')[0]
            for i, l in enumerate(x.get('legs') or [None]):
                if l is None:
                    res['jobs'].append({'wf': wf, 'name': x.get('name') or x['id'], 'c': L.norm_status(x['status']), 'r': x.get('reason') or '', 'steps': [], 'mk': {}, 'ec': [], 'ann': []})
                    continue
                o = {'wf': wf, 'name': l.get('name') or x['id'], 'c': L.norm_status(l['status']), 'r': (l.get('reason') or '') + ' ' + (l.get('error') or ''), 'steps': [], 'mk': {}, 'ec': [],
                     'ann': ann.get((x['key'], l.get('index', i)), [])}
                for s in l.get('steps') or []:
                    o['steps'].append([s.get('name'), L.norm_status(s.get('conclusion') or s.get('status')), (s.get('reason') or '') + ' ' + (s.get('error') or '')[:200]])
                    if s.get('outcome') == 'failure' and s.get('exit_code') not in (None, 0, -1):
                        o['ec'].append(s['exit_code'])
                    q = os.path.join(ld, s.get('log') or '')
                    if s.get('log') and os.path.isfile(q):
                        o['mk'].update(C.marks(open(q, encoding='utf-8', errors='replace', newline='').read()))
                res['jobs'].append(o)
    except ValueError:
        res['err'] = res['err'] or 'bad json: ' + open(rd + '/out', errors='replace').read()[-300:] + open(rd + '/err', errors='replace').read()[-300:]
    res['notes'] = res['notes'][:20] if 'notes' in res else []
    res['left'] = leftovers(rd)
    t, q = json.dumps(res), re.escape(rd)
    for a, b in ((q + r'/tmp/lci-(slots/[0-9a-f]+/w|ws-\w+)/' + re.escape(fx), 'WS'), (q + r'''/home/work/([^/\s"'\\]+)/\1(?![\w.-])''', 'WS'), (re.escape(w), 'WS'), (q + r'/home/work/_temp|' + q + r'/tmp/lci-temp-\d+', 'TEMP'),
                 (q + r'/tmp/lci-\w+', 'TMPD'), (q + '/home', '~'), (q, 'RUN')):
        t = re.sub(a, b, t)
    return json.loads(t)


def fixture(fx, v, modes):
    """All modes of one fixture. s1 and s2 share one clone, HOME and TMPDIR; the others have their own."""
    top = W + '/w/' + fx
    leftovers(top)
    wipe(top)
    o = {'fx': fx, 'r': {}, 'repo': {}}
    try:
        gh = C.github(fx, v.get('runs') or [])
        if sum(len(x['jobs']) for x in gh) > 130:
            raise RuntimeError('too many jobs for the time limit')
        a, ea = top + '/a/' + fx, None
        ea = env_of(top + '/a')
        clone(fx, a, v.get('sha'), ea)
        others = [m for m in modes if m not in ('s1', 's2')]
        for m in others:
            os.makedirs(top + '/' + m)
            subprocess.run(['cp', '-a', a, top + '/' + m + '/' + fx], check=True)
            subprocess.run(['git', '-C', top + '/' + m + '/' + fx, 'update-index', '-q', '--refresh'], env=ea, capture_output=True)
        if 'hosted' in modes:
            why = hosted_ok(a)
            if why:
                o['nohosted'] = why
                others.remove('hosted')
        if 's1' in modes:
            s0 = snap(a, ea)
            for m in ('s1', 's2'):
                o['r'][m] = lci(fx, a, top + '/a', ea, [])
                s = snap(a, ea)
                o['repo'][m] = changed(s0, s)
                s0 = s
        for m in others:
            t0 = tc() if m == 'hosted' else 0
            o['r'][m] = lci(fx, top + '/' + m + '/' + fx, top + '/' + m, env_of(top + '/' + m), ARGS[m.replace('old', '') or 's1'], os.environ.get('LCI_OLD') if m.startswith('old') else None)
            if m == 'hosted' and tc() != t0:
                o['toolcache'] = sorted(set(tc()) ^ set(t0))
    except Exception as e:
        o['skip'] = (repr(e) + ' ' + str((getattr(e, 'stderr', b'') or b'')[-200:]))[:400]
    if 'KEEP' not in os.environ:
        wipe(top)
    return o


def du(p):
    return int(subprocess.run(['du', '-sm', p], capture_output=True, text=True).stdout.split()[0])


def run(secs, names):
    ix = json.load(open(ROOT + '/findings/lc_index.json'))
    md = W + '/modes'
    os.makedirs(md, exist_ok=True)
    t = {}
    for l in open(W + '/res.jsonl'):
        x = json.loads(l); t[x['fx']] = x.get('s') or 0
    left = json.load(open(ROOT + '/findings/lc_classes.json'))['left']
    skipped = set(json.load(open(ROOT + '/findings/lc_classes.json'))['skipped'])
    done = {f[:-5] for f in os.listdir(md)}
    todo = names or [n for n in sorted(set(left) - SLOW) + sorted((n for n in t if n not in skipped and n in ix), key=lambda n: (t[n], n)) + sorted(SLOW) if n not in done]
    end, lock, it, cv, busy = time.time() + secs, threading.Lock(), iter(list(enumerate(todo))), threading.Condition(), [0, False]

    def worker():
        while time.time() < end:
            with lock:
                i, fx = next(it, (None, None))
            if fx is None:
                return
            with cv:  # nobody starts while the tool cache is emptied
                cv.wait_for(lambda: not busy[1])
                busy[0] += 1
            m = ['s1', 's2', 'hosted'] + ([] if os.path.exists(W + '/res/' + fx + '.json') else ['isolate'])
            o = fixture(fx, ix[fx], m)
            json.dump(o, open(md + '/' + fx + '.tmp', 'w')); os.rename(md + '/' + fx + '.tmp', md + '/' + fx + '.json')
            print(time.strftime('%H:%M:%S'), '%d/%d' % (i, len(todo)), fx, {k: v['s'] for k, v in o['r'].items()}, o.get('skip') or o.get('nohosted') or '', o.get('toolcache') or '', flush=True)
            with cv:
                busy[0] -= 1
                cv.notify_all()
                if not busy[1] and i % 5 == 0 and du(W + '/tools') > 450:
                    busy[1] = True
                    cv.wait_for(lambda: busy[0] == 0)
                    q = os.path.realpath(W + '/tools')
                    if q.endswith('/dt/lk/tools'):
                        subprocess.run(['chmod', '-R', 'u+rwX', q], capture_output=True)
                        shutil.rmtree(q, ignore_errors=True); os.makedirs(q)
                    busy[1] = False
                    cv.notify_all()
            if i % 10 == 0 and du(W) > 950:
                print('DISK', du(W), flush=True)
                os._exit(3)
    with cf.ThreadPoolExecutor(8) as ex:
        [f.result() for f in [ex.submit(worker) for _ in range(int(os.environ.get('LK_JOBS', '2')))]]


def rows(fx, gh, r):
    """{(kind, job, item): text} of the differences from GitHub."""
    o = {}
    for x in C.compare(fx, gh, r, C.ignores(fx)):
        k = (x[0], x[1], x[2].split(' GH=')[0] if x[0] == 'marker' else x[2] if x[0] in ('ann', 'anntext') else '')
        o['|'.join(k)] = x[2]
    return o


def cmp(names):
    out = {}
    for f in sorted(os.listdir(W + '/modes')):
        fx = f[:-5]
        if f.endswith('.tmp') or names and fx not in names:
            continue
        o = json.load(open(W + '/modes/' + f))
        if o.get('skip'):
            out[fx] = {'skip': o['skip']}
            continue
        gh = json.load(open(W + '/gh/' + fx + '.json'))
        r = dict(o['r'])
        if 'isolate' not in r:
            r['isolate'] = json.load(open(W + '/res/' + f))
        d = {m: rows(fx, gh, x) for m, x in r.items()}
        ks = sorted(set().union(*d.values()))
        out[fx] = {'modes': sorted(d), 'rows': {k: {m: d[m][k] for m in d if k in d[m]} for k in ks}, 'repo': o['repo'], 'warn': {m: x.get('warnings', []) for m, x in o['r'].items()},
                   'notes': {m: x.get('notes', []) for m, x in o['r'].items()}, 'gaps': {m: x.get('gaps', []) for m, x in r.items()}, 'left': {m: x['left'] for m, x in r.items()}, 'nohosted': o.get('nohosted')}
    json.dump(out, open(W + '/cmp.json', 'w'))
    return out


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'run':
        run(int(sys.argv[2]), sys.argv[3:])
    elif c == 'cmp':
        print(len(cmp(sys.argv[2:])))
    elif c == 'one':
        ix, m = json.load(open(ROOT + '/findings/lc_index.json')), sys.argv[2]
        for fx in sys.argv[3:]:
            v = ix.get(fx) or {}
            o = fixture(fx, v, ['s1', 's2'] if m in ('s1', 's2') else [m])
            print('##', fx, o.get('skip') or o.get('nohosted') or '')
            for k, r in o['r'].items():
                print(' #', k, r['s'], 'exit', r['exit'], 'left', r['left'], 'warnings', r.get('warnings'), 'repo', o['repo'].get(k))
                for a, b in rows(fx, C.github(fx, v.get('runs') or []), r).items():
                    print('    ', a.split('|')[0], '|', a.split('|')[1], '|', b[:300])
