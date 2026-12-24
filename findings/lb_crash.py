#!/usr/bin/env python3
"""Crash driver: kill lci at a seeded moment, then check that later runs give what GitHub gives.

Usage: lb_crash.py <worker> <first seed> <count> [topic,topic]     results: $LB/res-<worker>.jsonl
Environment: LB (scratch folder), LCI (binary, default: lci on PATH), LB_MORE (more kills per seed). Needs out/lb-<topic>-{g,r}/gh.json.
Each lci runs in its own session; only processes whose environment names the worker folder are stopped, by pid.
"""
import ctypes, hashlib, json, math, os, random, re, select, shutil, signal, struct, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import linux_host as H  # noqa: E402
import local as L  # noqa: E402

LB = os.environ['LB']
LCI = os.environ.get('LCI') or shutil.which('lci')
TOPICS = ['py', 'node', 'snap', 'go', 'c', 'svc', 'ctr', 'art', 'cache', 'tsk', 'git', 'mat', 'rem']
URL = 'https://github.com/sankalphs/lci-difftest.git'
libc = ctypes.CDLL(None, use_errno=True)


class Watch:
    """Counts changes below some folders (inotify)."""
    MASK = 0x100 | 0x2 | 0x40 | 0x80 | 0x200 | 0x4  # create modify moved_from moved_to delete attrib

    def __init__(self, dirs):
        self.fd = libc.inotify_init1(0o4000 | 0o2000000)
        self.wd, self.n = {}, 0
        for d in dirs:
            self.add(d)

    def add(self, d):
        for r, ds, _ in os.walk(d):
            w = libc.inotify_add_watch(self.fd, r.encode(), self.MASK)
            if w >= 0:
                self.wd[w] = r

    def poll(self, t):
        if not select.select([self.fd], [], [], t)[0]:
            return
        try:
            b = os.read(self.fd, 1 << 16)
        except OSError:
            return
        i = 0
        while i < len(b):
            w, m, _, ln = struct.unpack_from('iIII', b, i)
            name = b[i + 16:i + 16 + ln].rstrip(b'\0').decode(errors='replace')
            i += 16 + ln
            self.n += 1
            if m & 0x40000000 and m & 0x180 and w in self.wd:
                self.add(os.path.join(self.wd[w], name))

    def close(self):
        os.close(self.fd)


def mine(tag):
    """pids whose environment or cwd names the folder tag."""
    out = []
    for p in os.listdir('/proc'):
        if not p.isdigit() or int(p) == os.getpid():
            continue
        try:
            e = open(f'/proc/{p}/environ', 'rb').read()
            if tag.encode() in e:
                out.append((int(p), open(f'/proc/{p}/cmdline', 'rb').read().replace(b'\0', b' ').decode(errors='replace')[:120]))
        except OSError:
            pass
    return out


def reap(tag):
    for p, _ in mine(tag):
        try:
            os.kill(p, signal.SIGKILL)
        except OSError:
            pass


def git(d, *a, env=None, check=True):
    return subprocess.run(['git', '-C', d] + list(a), env=env, capture_output=True, text=True, check=check).stdout


class Worker:
    def __init__(self, name):
        self.dir = os.path.join(LB, 'w', name)
        for d in ('home', 'tmp', 'tc', 'actions', 'r'):
            os.makedirs(os.path.join(self.dir, d), exist_ok=True)
        os.environ['DT_HOME'] = os.path.join(self.dir, 'home')
        e = H.clean_env()
        e.update(TMPDIR=os.path.join(self.dir, 'tmp'), LCI_TOOL_CACHE=os.environ.get('LB_TC') or os.path.join(self.dir, 'tc'),
                 LCI_ACTIONS_DIR=os.path.join(self.dir, 'actions'), npm_config_cache=os.path.join(LB, 'npm'), LB_WORKER=self.dir)
        for k in list(e):
            if k.startswith('CLAUDE') or k in ('AI_AGENT', 'LB', 'LB_TC', 'LCI', 'DT_HOME', 'DIFFTEST_WORK', 'FD', 'OLD'):
                del e[k]
        self.env = e
        self.gitcfg = os.path.join(e['HOME'], '.gitconfig')
        self.gitcfg0 = open(self.gitcfg).read()

    def clone(self, topic):
        d = os.path.join(self.dir, 'r', topic)
        shutil.rmtree(d, ignore_errors=True)
        m = os.path.join(LB, 'mirror', topic)
        subprocess.run(['git', 'clone', '-q', '--single-branch', '-b', f'fx/lb-{topic}-g', 'file://' + m, d], check=True, env=self.env)
        git(d, 'fetch', '-q', 'origin', f'fx/lb-{topic}-r:fx/lb-{topic}-r', env=self.env)
        git(d, 'remote', 'set-url', 'origin', URL)
        git(d, 'branch', '--unset-upstream', check=False)
        for r in git(d, 'for-each-ref', '--format=%(refname)', 'refs/remotes').split():
            git(d, 'update-ref', '--no-deref', '-d', r, check=False)
        return d

    def state(self, d):
        """What belongs to the user: refs, HEAD, index entries, config, hooks, lock files, global config."""
        g = os.path.join(d, '.git')
        s = {'refs': git(d, 'for-each-ref'), 'head': open(g + '/HEAD').read(), 'config': open(g + '/config').read(),
             'index': hashlib.sha1(git(d, 'ls-files', '-s', '-v').encode()).hexdigest(),
             'hooks': sorted(os.listdir(g + '/hooks')) if os.path.isdir(g + '/hooks') else [],
             'top': sorted(x for x in os.listdir(g) if x not in ('lci', 'index', 'ORIG_HEAD', 'FETCH_HEAD', 'COMMIT_EDITMSG')),
             'tracked': git(d, 'diff', 'HEAD', '--stat'), 'gitconfig': open(self.gitcfg).read() if os.path.exists(self.gitcfg) else None}
        return s

    def lci(self, d, *a, t=150):
        try:
            p = subprocess.run([LCI] + list(a), cwd=d, env=self.env, capture_output=True, text=True, errors='replace', timeout=t, start_new_session=True)
            return p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            return 'timeout', (e.stdout or b'').decode(errors='replace'), (e.stderr or b'').decode(errors='replace')

    def killed(self, d, args, sig, when):
        """Start lci run, stop it with sig at when = ('t', seconds) or ('n', changes). Returns the exit code or None when it ended first."""
        w = Watch([os.path.join(d, '.git'), os.path.join(self.dir, 'tmp'), d if when[2:] else os.path.join(d, '.git')]) if when[0] == 'n' else None
        p = subprocess.Popen([LCI] + args, cwd=d, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        t0 = time.time()
        while p.poll() is None and time.time() - t0 < 120:
            if when[0] == 't':
                if time.time() - t0 >= when[1]:
                    break
                time.sleep(min(0.01, max(0, when[1] - (time.time() - t0))))
            else:
                w.poll(0.05)
                if w.n >= when[1]:
                    break
        if w:
            w.close()
        early = p.poll() is not None
        if early and w and w.n > 5:
            NMAX[self.topic] = max(1, min(NMAX.get(self.topic, 9), math.log10(w.n)))
        if not early:
            if sig == 'INT2':
                p.send_signal(signal.SIGINT)
                time.sleep(0.3)
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGINT)
            elif sig == 'KILLPG':
                os.killpg(p.pid, signal.SIGKILL)
            elif sig == 'TERMKILL':  # timeout -k 1
                p.send_signal(signal.SIGTERM)
                time.sleep(1)
                if p.poll() is None:
                    p.kill()
            else:
                p.send_signal(getattr(signal, 'SIG' + sig))
        try:
            p.communicate(timeout=90)
        except subprocess.TimeoutExpired:
            return 'hang'
        return 'early' if early else p.returncode


def expected(topic, st):
    g = json.load(open(os.path.join(ROOT, 'out', f'lb-{topic}-{st}', 'gh.json')))
    return {k: (j['conclusion'], j['markers']) for k, j in g['jobs'].items()}


def got(out):
    try:
        r = json.loads(out)
    except ValueError:
        return None, {'bad json': out[-300:]}
    res = r.get('result') or {}
    ld = res.get('log_dir') or ''
    p = os.path.join(ld, 'result.json')
    full = json.load(open(p)) if os.path.exists(p) else res
    jobs = {}
    for j in full.get('jobs', []):
        wf = j['key'].split('/')[0]
        legs = j.get('legs') or []
        if not legs:
            jobs[wf + '/' + (j.get('name') or j['id'])] = (L.norm_status(j.get('status')), None, j.get('reason', ''))
        for g in legs:
            m = {}
            src = ld
            for s in g.get('steps') or []:
                lp = os.path.join(src, s.get('log') or '')
                if s.get('log') and os.path.isfile(lp):
                    m.update(L.markers_from(open(lp, errors='replace').read()))
            jobs[wf + '/' + g.get('name', j['id'])] = (L.norm_status(g.get('status')), m, g.get('reason', '') + ' ' + g.get('error', ''))
    return jobs, r.get('error')


def compare(exp, jobs, err, part=False):
    if jobs is None:
        return [str(err)]
    bad = []
    if err and err.get('code') not in ('run.job_failed', 'usage.no_failed_jobs', 'usage.no_run'):
        bad.append('error ' + json.dumps(err)[:300])
    for k, (c, m) in exp.items():
        if k not in jobs:
            if not part:
                bad.append(f'{k}: missing')
            continue
        lc, lm, why = jobs[k]
        if lc != c and not (part and 'not' in why):
            bad.append(f'{k}: GitHub {c}, lci {lc} ({why.strip()})')
        elif lm and 'cached' not in why:  # a cached leg has no log
            for x, v in m.items():
                if lm.get(x) != v and not ('reused' in why and x not in lm):
                    bad.append(f'{k}: {x} GitHub {v!r} lci {lm.get(x)!r}')
    return bad


BADTXT = re.compile(r'panic|internal\.|runtime error|unexpected end of JSON|invalid character|no such file', re.I)


DUR = {}
NMAX = {}


def one(w, seed, topics, rec):
    r = random.Random(seed)
    topic = topics[seed % len(topics)]
    w.topic = topic
    d = w.clone(topic)
    mode = r.choice([[], [], ['--isolate'], ['--no-cache'], ['--isolate', '--no-cache']])
    st = r.choice('gr')
    git(d, 'switch', '-q', f'fx/lb-{topic}-{st}')
    log = {'seed': seed, 'topic': topic, 'mode': mode, 'state': st, 'kills': [], 'bad': [], 'info': []}
    greens = set()
    bad = log['bad'].append
    t0 = time.time()

    def full(s, what, extra=()):
        t1 = time.time()
        c, o, e = w.lci(d, 'run', '--json', *mode, *extra)
        DUR[topic] = max(0.3, min(time.time() - t1, 12))
        jobs, err = got(o)
        b = compare(expected(topic, s), jobs, err, bool(extra))
        if c == 'timeout':
            b = ['timeout']
        if b:
            bad([what, s, b, e[-300:]])
        ok = all(x[0] in ('success', 'skipped') for x in expected(topic, s).values())
        if not b and not extra and (c == 0) != ok:
            bad([what, s, f'exit {c}', ''])
        if not b and ok and not extra:
            greens.add(s)
        return c

    if r.random() < .5:
        full(st, 'warm')
    u0 = w.state(d)
    warmT = DUR.get(topic, 1.5)
    for i in range(r.choice([1, 2, 3, 4]) + int(os.environ.get('LB_MORE', 0))):
        sig = r.choice(['KILL', 'KILL', 'KILLPG', 'TERM', 'INT', 'INT2', 'HUP', 'TERMKILL'])
        when = ('t', r.uniform(0.02, warmT)) if r.random() < .5 else ('n', int(10 ** r.uniform(0, NMAX.get(topic, 3))))
        extra = r.choice([[], [], [], ['--failed'], ['--rerun', 'last']])
        c = w.killed(d, ['run', '--json'] + mode + extra, sig, when)
        log['kills'].append([sig, when, extra, c])
        for lk in ('index.lock', 'HEAD.lock', 'config.lock', 'packed-refs.lock'):
            if os.path.exists(os.path.join(d, '.git', lk)):
                bad(['lock', lk, 'left after ' + sig, ''])
                if r.random() < .5:
                    os.remove(os.path.join(d, '.git', lk))
        left = mine(w.dir)
        if left:
            log['info'].append(['left', sig, [x[1] for x in left]])
            if r.random() < .5:
                reap(w.dir)
        if c == 'hang':
            bad(['kill', sig, 'hang after signal', ''])
            reap(w.dir)
        c, o, _ = w.lci(d, 'status', '--local', '--json')
        try:
            ready = (json.loads(o).get('result') or {}).get('ready')
        except ValueError:
            ready = o[:200]
        exp = expected(topic, st)
        if ready is True and any(x[0] == 'failure' for x in exp.values()):
            bad(['status', st, 'ready for a red commit', ''])
    q = [['logs'], ['trace'], ['doctor', '--json'], ['cache', 'info', '--json'], ['tools', 'list', '--json'], ['plan', '--json'], ['logs', '--json']]
    for a in r.sample(q, 2):
        c, o, e = w.lci(d, *a)
        if c in (10, 'timeout') or c < 0 or BADTXT.search(o[:3000] + e):
            log['info'].append(['cmd', a, c, (o[-300:] + e[-300:])])
    k = r.random()
    if k < .2:
        full(st, 'failed', ('--failed',))
    elif k < .4:
        full(st, 'rerun', ('--rerun', 'last'))
    full(st, 'next')
    if os.path.exists(os.path.join(d, '.git', 'index.lock')):
        bad(['lock', 'index.lock', 'still there after the next run', ''])
        os.remove(os.path.join(d, '.git', 'index.lock'))
    u1 = w.state(d)
    for x in u0:
        if u0[x] != u1[x]:
            bad(['user', x, str(u0[x])[-300:], str(u1[x])[-300:]])
    if u1['gitconfig'] != w.gitcfg0:
        open(w.gitcfg, 'w').write(w.gitcfg0)
    ot = 'r' if st == 'g' else 'g'
    git(d, 'switch', '-q', f'fx/lb-{topic}-{ot}')
    full(ot, 'other')
    git(d, 'switch', '-q', f'fx/lb-{topic}-{st}')
    if r.random() < .5:
        full(st, 'back')
    f = subprocess.run(['git', '-C', d, 'fsck', '--connectivity-only'], capture_output=True, text=True, env=w.env)
    if f.returncode:
        bad(['fsck', '', f.stderr[-300:], ''])
    left = mine(w.dir)
    if left:
        log['info'].append(['left at end', [x[1] for x in left]])
        reap(w.dir)
    log['sec'] = round(time.time() - t0, 1)
    rec.write(json.dumps(log) + '\n')
    rec.flush()


if __name__ == '__main__':
    signal.signal(signal.SIGHUP, signal.SIG_DFL)  # under nohup lci would inherit the ignored signal
    name, a, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    ts = sys.argv[4].split(',') if len(sys.argv) > 4 else TOPICS
    wk = Worker(name)
    with open(os.path.join(LB, f'res-{name}.jsonl'), 'a') as rec:
        for s in range(a, a + n):
            try:
                one(wk, s, ts, rec)
            except Exception as e:  # keep going; the record names the seed
                rec.write(json.dumps({'seed': s, 'driver': repr(e)}) + '\n')
                rec.flush()
                reap(wk.dir)
