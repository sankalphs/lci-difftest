#!/usr/bin/env python3
"""Run the repro of each open issue (sankalphs/lci #859 to #1525) with one lci binary and say if it still happens.

  python3 findings/repro.py --lci /path/to/lci                       all cases
  python3 findings/repro.py --lci lci --only 1288,1300-1310,949-c1   some issues
  python3 findings/repro.py --lci lci --group leg-cache-key          one root cause (findings/la.md)
  python3 findings/repro.py --lci lci --class damage --jobs 2        one class
  python3 findings/repro.py --list [filters]                         names only, runs nothing

Verdicts: still = the wrong behaviour of the issue; fixed = the behaviour of GitHub, or the one that the issue
asks for; unclear = neither (broken environment, or a third behaviour); not-run = the case may not run on a
developer machine, or a tool is missing. The case format is described in findings/repro.md.
"""
import argparse, collections, concurrent.futures as cf, json, os, re, shutil, signal, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, 'repro')
URL = 'https://github.com/sankalphs/lci-difftest.git'
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_'
                   r'|^GIT_|^LCI_|^AWS_|^RUNNER_|^MAKE|^npm_|^XDG_|^VIRTUAL_ENV$|^NODE_PATH$|^PYTHONPATH$|^BASH_ENV$|^CDPATH$|^CI$|^TMUX|^SSH_', re.I)
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$', re.M)
MISSING = '<no value>'
# a failure for one of these reasons is no proof of the right behaviour
BROKEN = re.compile(r'could not resolve host|no such host|\bENOTFOUND\b|EAI_AGAIN|proxyconnect|403 forbidden|connect_rejected|tunnel failed'
                    r'|cannot connect to the docker daemon|no space left on device|toomanyrequests|rate limit exceeded|TLS handshake timeout', re.I)


# ---------- facts: what one command showed ----------
def status(s):
    s = (s or '').lower()
    return {'passed': 'success', 'ok': 'success', 'failed': 'failure'}.get(s, s)


def envelope(text):
    """The JSON answer of lci in the output of a command (None when there is none)."""
    dec, i = json.JSONDecoder(), 0
    while True:
        i = text.find('{', i)
        if i < 0:
            return None
        try:
            d, end = dec.raw_decode(text, i)
            if isinstance(d, dict) and str(d.get('schema', '')).startswith('lci/'):
                return d
            i = max(end, i + 1)
        except ValueError:
            i = text.find('\n', i)
            if i < 0:
                return None


class Step:
    def __init__(self, code, out, err, timed_out):
        self.exit, self.out, self.err, self.timed_out = code, out, err, timed_out
        self.env = envelope(out)
        self.jobs, self.full, self.logs, self.failed = {}, {}, '', ''
        r = (self.env or {}).get('result') or {}
        d = r.get('log_dir') or ''
        self.full = r
        try:
            self.full = json.load(open(os.path.join(d, 'result.json'), encoding='utf-8'))
        except (OSError, ValueError):
            pass
        for j in self.full.get('jobs') or r.get('jobs') or []:
            wf = (j.get('key') or '').split('/')[0]
            legs = j.get('legs') or []
            if not legs:
                self.jobs[wf + '/' + (j.get('name') or j.get('id') or '')] = self.leg(j, d)
            for leg in legs:
                self.jobs[wf + '/' + (leg.get('name') or j.get('id') or '')] = self.leg(leg, d)

    def leg(self, leg, d):
        o = {'conclusion': status(leg.get('status')), 'reason': leg.get('reason') or '', 'error': leg.get('error') or '',
             'steps': [], 'names': [], 'codes': [], 'markers': {}, 'log': '', 'cached': bool(leg.get('cached'))}
        for st in leg.get('steps') or []:
            o['steps'].append(status(st.get('conclusion') or st.get('status')))
            o['names'].append(st.get('name') or '')
            if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
                o['codes'].append(st['exit_code'])
            p = os.path.join(d, st.get('log') or '')
            if st.get('log') and os.path.isfile(p):
                t = open(p, encoding='utf-8', errors='replace').read()
                o['log'] += t + '\n'
                o['markers'].update({k: v.rstrip('\r') for k, v in MARK.findall(t)})
        self.logs += o['log']
        if o['conclusion'] == 'failure':
            self.failed += o['log']
        return o

    def fact(self, what):
        """The value of one fact. MISSING when this command gave nothing that could show it."""
        if self.timed_out:
            return 'timeout' if what == 'exit' else MISSING
        if what.startswith('marker '):
            v = dict((k, v) for k, v in MARK.findall(self.out)).get(what[7:])
            return MISSING if v is None else v.rstrip('\r')
        if what.startswith('text '):
            t = self.out + self.err
            return bool(re.search(what[5:], t, re.S)) if t.strip() else MISSING
        if what == 'exit':
            return self.exit if (self.out + self.err).strip() else MISSING
        if self.env is None:
            return MISSING
        if what == 'ok':
            return self.env.get('ok')
        if what.startswith('error.'):
            e = self.env.get('error') or {}
            return e.get(what[6:]) or 'none'
        if what.startswith('json '):
            v = self.env
            for p in what[5:].split('.'):
                try:
                    v = v[int(p)] if isinstance(v, list) else v[p]
                except (KeyError, IndexError, TypeError, ValueError):
                    return MISSING
            return v
        r = self.env.get('result') or {}
        m = re.match(r'(gap|warning|notice|failure|annotation|annotations|answer|log) (.*)$', what, re.S)
        if m:
            k, rx = m.groups()
            if k == 'answer':
                return bool(re.search(rx, json.dumps(self.env, ensure_ascii=False)))
            if k == 'log':
                return bool(re.search(rx, self.logs)) if self.logs else MISSING
            if k == 'notice':
                return any(re.search(rx, json.dumps(x, ensure_ascii=False)) for n in ('gaps', 'warnings') for x in self.full.get(n) or r.get(n) or [])
            src = {'gap': 'gaps', 'warning': 'warnings', 'failure': 'failures', 'annotation': 'annotations', 'annotations': 'annotations'}[k]
            lst = self.full.get(src) or r.get(src) or []
            hits = [bool(re.search(rx, json.dumps(x, ensure_ascii=False))) for x in lst]
            return sum(hits) if k == 'annotations' else any(hits)
        m = re.match(r'job (.+?)(?: (steps|names|codes|reason|error|cached)| step (\d+)| marker (\S+)| log (.+))?$', what, re.S)
        if m:
            if not self.jobs:  # lci ran nothing, for this file (refused) or for another one (not run)
                refused = str((self.env.get('error') or {}).get('code', '')).startswith('config.')
                named = m.group(1).split('/')[0] in json.dumps(self.env, ensure_ascii=False)
                return MISSING if not refused or any(m.groups()[1:]) else 'refused' if named else 'not run'
            j = self.jobs.get(m.group(1))
            if j is None:  # a job name without its workflow file, when only one file has it
                hit = [k for k in self.jobs if k.split('/', 1)[1] == m.group(1)]
                j = self.jobs[hit[0]] if len(hit) == 1 else None
            if j is None:
                return 'absent' if m.group(0) == 'job ' + m.group(1) else MISSING
            if m.group(2):
                return ' | '.join(j['names']) if m.group(2) == 'names' else j[m.group(2)]
            if m.group(3):
                i = int(m.group(3)) - 1
                return j['steps'][i] if i < len(j['steps']) else MISSING
            if m.group(4):
                return j['markers'].get(m.group(4), 'not printed' if j['steps'] else MISSING)
            if m.group(5):
                return bool(re.search(m.group(5), j['log'], re.S)) if j['log'] else MISSING
            return j['conclusion']
        raise ValueError('unknown fact: ' + what)


def same(value, want):
    if isinstance(want, dict):
        if 'any' in want:
            return any(same(value, w) for w in want['any'])
        if 're' in want:
            return type(value) in (str, int) and value != MISSING and bool(re.search(want['re'], str(value), re.S))
        raise ValueError('unknown value: %r' % want)
    return type(value) is type(want) and value == want


def judge(case, steps):
    """still / fixed / unclear and the reasons."""
    why, seen = [], set()

    def get(c):
        n = c.get('step', len(case['run']))
        return steps[n - 1].fact(c['fact']) if n <= len(steps) else MISSING
    for g in case.get('guard', []):
        v = get(g)
        if not same(v, g['is']):
            why.append('guard %s is %r, not %r' % (g['fact'], v, g['is']))
    for c in case['check']:
        v = get(c)
        if c.get('enough'):  # a gap or a warning that closes the issue also when the result stays
            if same(v, c['fixed']):
                seen.add('enough')
                why.append('%s = %r' % (c['fact'], v))
            continue
        s, f = same(v, c['still']), same(v, c['fixed'])
        seen.add('still' if s and not f else 'fixed' if f and not s else 'unclear')
        why.append('%s = %.120r%s' % (c['fact'], v, '' if s != f else ' (still: %.80r, fixed: %.80r)' % (c['still'], c['fixed'])))
    if 'enough' in seen and not any(w.startswith('guard ') for w in why):
        return 'fixed', why
    if any(w.startswith('guard ') for w in why) or 'unclear' in seen or not seen:
        return 'unclear', why
    if 'fixed' in seen:
        hit = next((m for s in steps for m in [BROKEN.search(json.dumps((s.full or {}).get('failures') or [], ensure_ascii=False) + s.failed)] if m), None)
        if hit:
            return 'unclear', ['the environment looks broken: ' + hit.group(0)] + why
    if case.get('one_fix_is_enough') and 'fixed' in seen:  # the issue is closed by a gap or by the right result
        return 'fixed', why
    if seen == {'still', 'fixed'}:
        return 'still', ['only in part'] + why
    return seen.pop(), why


# ---------- running ----------
def link_rustup(rustup):
    """A private rustup home with the default toolchain of the user as a link: cargo works. The link has a name of its own
    (`repro-host`): under the real name `rustup toolchain install stable` in a case would update the toolchain of the user."""
    src = os.environ.get('RUSTUP_HOME') or os.path.expanduser('~/.rustup')
    if os.path.exists(rustup) or not os.path.isfile(src + '/settings.toml'):
        return
    m = re.search(r'^default_toolchain = "(.+)"', open(src + '/settings.toml').read(), re.M)
    if m and os.path.isdir(src + '/toolchains/' + m.group(1)):
        os.makedirs(rustup + '/toolchains')
        os.symlink(src + '/toolchains/' + m.group(1), rustup + '/toolchains/repro-host')
        open(rustup + '/settings.toml', 'w').write('version = "12"\ndefault_toolchain = "repro-host"\nprofile = "minimal"\n')


def own_env(top, lci, cache, rustup, url, old):
    env = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
    home, tmp, bindir = (os.path.join(top, d) for d in ('home', 'tmp', 'bin'))
    for d in (home, tmp, bindir):
        os.makedirs(d, exist_ok=True)
    if not os.path.lexists(os.path.join(bindir, 'lci')):
        os.symlink(lci, os.path.join(bindir, 'lci'))
        if old:
            os.symlink(old, os.path.join(bindir, 'lci-old'))
    with open(os.path.join(home, '.gitconfig'), 'w') as f:
        f.write('[user]\n\tname = difftest\n\temail = difftest@example.invalid\n')
    env.update(HOME=home, LANG='C.UTF-8', FIXTURES=url, TMPDIR=tmp, LCI_TOOL_CACHE=cache, RUSTUP_HOME=rustup, PATH=bindir + os.pathsep + env.get('PATH', ''),
               GRADLE_USER_HOME=os.path.join(home, '.gradle'), TOP=top,
               JAVA_TOOL_OPTIONS=(env.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + home).strip())
    return env


def ours(top):
    """Processes that name this case folder in their environment or working folder (Linux only)."""
    key, pids = os.path.realpath(top).encode(), []
    for p in os.listdir('/proc') if os.path.isdir('/proc') else []:
        if not p.isdigit() or int(p) == os.getpid():
            continue
        try:
            env = open('/proc/%s/environ' % p, 'rb').read().split(b'\0')
            cwd = os.readlink('/proc/%s/cwd' % p).encode()
        except OSError:
            continue
        if any(e.startswith((b'HOME=' + key + b'/', b'TMPDIR=' + key + b'/')) for e in env) or cwd == key or cwd.startswith(key + b'/'):
            pids.append(int(p))
    return pids


def shell(cmd, cwd, env, limit):
    with tempfile.TemporaryFile() as o, tempfile.TemporaryFile() as e:
        p = subprocess.Popen(['bash', '-c', cmd], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=o, stderr=e,
                             start_new_session=True)
        late = False
        try:
            p.wait(max(limit, 1))
        except subprocess.TimeoutExpired:
            late = True
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
        o.seek(0), e.seek(0)
        return Step(p.returncode, o.read(50 << 20).decode('utf-8', 'replace'), e.read(5 << 20).decode('utf-8', 'replace'), late)


def remove(path, base):
    real = os.path.realpath(path)
    if os.path.islink(path) or not real.startswith(os.path.realpath(base) + os.sep):
        return
    for d, sub, _ in os.walk(real):  # a step can leave folders without the permission to read or change them
        for x in sub:
            x = os.path.join(d, x)
            if not os.path.islink(x) and os.lstat(x).st_uid == os.geteuid():
                os.chmod(x, 0o700)
    shutil.rmtree(real, ignore_errors=True)


def size(path):
    n = 0
    for d, _, fs in os.walk(path):
        for f in fs:
            try:
                n += os.lstat(os.path.join(d, f)).st_blocks * 512
            except OSError:
                pass
    return n


def tool(name):
    if name == 'docker':
        return shutil.which('docker') and subprocess.run(['docker', 'version'], capture_output=True).returncode == 0
    if name == 'root':
        return os.geteuid() == 0
    if name == 'user':
        return os.geteuid() != 0
    return shutil.which(name)


def run_case(case, a, base, worker):
    t0, name = time.time(), case['issue']
    res = {k: case.get(k) for k in ('issue', 'title', 'class', 'group', 'main_only')}
    if case.get('not_run'):
        return dict(res, verdict='not-run', why=[case['not_run']], seconds=0)
    lack = [n for n in case.get('needs', []) if not (a.old_lci if n == 'lci-old' else tool(n))]
    if lack:
        return dict(res, verdict='not-run', why=['needs ' + ', '.join(lack)], seconds=0)
    top = os.path.join(base, 'case-' + name)
    cache = os.path.join(base, 'toolcache-%d' % worker)
    os.makedirs(cache, exist_ok=True)
    os.makedirs(top)
    if not a.rustup_home and {'cargo', 'rustup'} & set(case.get('needs') or []):
        link_rustup(os.path.join(top, 'rustup'))
    env, steps, limit = own_env(top, a.lci, cache, a.rustup_home or os.path.join(top, 'rustup'), a.url, a.old_lci), [], case.get('limit', a.limit)
    folder = case.get('dir', 'r')
    repo = os.path.join(top, folder)
    try:
        if case.get('fixture'):
            br, sha = 'fx/' + case['fixture'], case['commit']
            pre = "git clone -q --single-branch -b '%s' '%s' %s && cd %s && git checkout -q -B '%s' %s" % (br, a.url, folder, folder, br, sha)
            if not case.get('pushed'):  # lci runs before the push: the branch is not on the remote yet
                pre += " && git branch -q --unset-upstream && git update-ref -d 'refs/remotes/origin/%s'" % br
            for wait in (0, 3, 10):
                time.sleep(wait)
                s = shell(pre, top, env, 90)
                if s.exit == 0:
                    break
                remove(repo, base)
            else:
                return dict(res, verdict='unclear', why=['clone failed: ' + s.err[-300:]], seconds=round(time.time() - t0, 1))
        else:
            os.makedirs(repo)
        t1 = time.time()
        for cmd in case['run']:
            steps.append(shell(cmd, repo, env, limit - (time.time() - t1)))
        verdict, why = judge(case, steps)
        if verdict == 'unclear' or a.verbose:
            for i, s in enumerate(steps, 1):
                e = (s.env or {}).get('error')
                why.append('step %d: exit %s%s%s %s %s' % (i, s.exit, ', timed out' if s.timed_out else '',
                           '' if s.env else ', no lci JSON', json.dumps(e)[:300] if e else (s.err or '' if s.env else s.err + s.out)[-300:].strip(),
                           ' '.join('%s=%s%s' % (k, v['conclusion'], v['markers'] or '') for k, v in list(s.jobs.items())[:8])[:500]))
        failed = [{k: f.get(k) for k in ('job', 'step', 'error', 'tail')} for s in steps
                  for f in s.full.get('failures') or ((s.env or {}).get('result') or {}).get('failures') or [] if isinstance(f, dict)]
        for f in failed:
            f['tail'] = [str(x)[:300] for x in (f['tail'] or [])[-6:]]
        return dict(res, verdict=verdict, why=why, failures=failed[:12], seconds=round(time.time() - t0, 1), size=size(top))
    except Exception as e:  # one broken case must not end the suite
        return dict(res, verdict='unclear', why=['runner: %s: %s' % (type(e).__name__, e)], seconds=round(time.time() - t0, 1))
    finally:
        for cmd in case.get('after', []):
            shell(cmd, top, env, 60)
        for pid in ours(top):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        if not a.keep:
            remove(top, base)
        if size(cache) > a.cache_mb << 20:
            remove(cache, base)


def number(name):
    return int(re.match(r'\d+', name).group())


def choose(cases, a):
    if a.only:
        ok = set()
        for part in a.only.split(','):
            m = re.fullmatch(r'(\d+)-(\d+)', part.strip())
            ok |= {c['issue'] for c in cases if (int(m[1]) <= number(c['issue']) <= int(m[2]) if m
                   else part.strip() in (c['issue'], c['issue'].split('-')[0]))}
        cases = [c for c in cases if c['issue'] in ok]
    if a.group:
        cases = [c for c in cases if c.get('group') in a.group.split(',')]
    if a.cls:
        cases = [c for c in cases if c.get('class') in a.cls.split(',')]
    return cases


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--lci', help='the lci binary to test')
    p.add_argument('--old-lci', help='a second, older lci binary (5b2d0a9) for the few cases about an upgrade')
    p.add_argument('--only', help='issue numbers and ranges: 1288,1300-1310')
    p.add_argument('--group', help='root cause ids, comma separated')
    p.add_argument('--class', dest='cls', help='"damage", "false green", "false red", "wrong text", "enhancement", "docs"')
    p.add_argument('--jobs', type=int, default=1, help='cases at the same time (default 1)')
    p.add_argument('--limit', type=int, default=180, help='seconds for one case (default 180)')
    p.add_argument('--json', help='write the results to this file')
    p.add_argument('--tmp', help='parent of the temp folder (default: the system temp folder)')
    p.add_argument('--url', default=URL, help='the fixture repository, or a local clone that has the fx/ branches')
    p.add_argument('--cache-mb', type=int, default=300, help='empty the private tool cache above this size')
    p.add_argument('--rustup-home', help='use this rustup folder (the rust cases then install toolchains there; default: a private one)')
    p.add_argument('--keep', action='store_true', help='keep the folder of each case')
    p.add_argument('--list', action='store_true')
    p.add_argument('-v', '--verbose', action='store_true')
    a = p.parse_args()
    cases = [json.load(open(os.path.join(CASES, f), encoding='utf-8')) for f in os.listdir(CASES) if f.endswith('.json')]
    cases = choose(sorted(cases, key=lambda c: (number(c['issue']), c['issue'])), a)
    if a.list:
        for c in cases:
            print('%-8s %-12s %-22s %s%s' % (c['issue'], c['class'], c['group'], 'NOT RUN ' if c.get('not_run') else '', c['title'][:110]))
        return 0
    found = shutil.which(a.lci or '')
    if not found:
        p.error('--lci: no such program: %s' % a.lci)
    a.lci = os.path.realpath(found)
    if a.old_lci:
        a.old_lci = os.path.realpath(shutil.which(a.old_lci) or p.error('--old-lci: no such program'))
    os.umask(0o022)
    base = os.path.realpath(tempfile.mkdtemp(prefix='lci-repro-', dir=a.tmp))
    results, free = [], list(range(max(1, a.jobs)))

    stop = []
    signal.signal(signal.SIGTERM, lambda *_: stop.append(1))  # finish the running cases, start no more
    for n in ('SIGHUP', 'SIGINT', 'SIGQUIT'):  # nohup and `&` hand an ignored signal down to lci, which changes some cases
        if signal.getsignal(getattr(signal, n)) == signal.SIG_IGN:
            signal.signal(getattr(signal, n), lambda *_: None)

    def one(c):
        if stop:
            return dict({k: c.get(k) for k in ('issue', 'title', 'class', 'group')}, verdict='not-run', why=['stopped'], seconds=0)
        w = free.pop()
        try:
            return run_case(c, a, base, w)
        finally:
            free.append(w)
    try:
        with cf.ThreadPoolExecutor(max(1, a.jobs)) as ex:
            for f in cf.as_completed([ex.submit(one, c) for c in cases]):
                r = f.result()
                results.append(r)
                print('%-8s %-8s %5.1fs  %s' % (r['issue'], r['verdict'], r['seconds'], r['title'][:100]), flush=True)
                if r['verdict'] == 'unclear' or a.verbose or 'only in part' in r['why']:
                    for w in r['why']:
                        print('           ' + w.replace('\n', ' ')[:400], flush=True)
    finally:
        if a.keep:
            print('kept: ' + base)
        else:
            remove(base, os.path.dirname(base))
            if os.path.exists(base):
                print('could not remove all of %s (files of another owner?)' % base)
    results.sort(key=lambda r: (number(r['issue']), r['issue']))
    groups = collections.defaultdict(collections.Counter)
    for r in results:
        groups[r['group'] or 'single'][r['verdict']] += 1
    print('\nroot cause               still fixed unclear not-run')
    for g, c in sorted(groups.items(), key=lambda x: (x[0] == 'single', x[0])):
        print('%-24s %5d %5d %7d %7d' % (g, c['still'], c['fixed'], c['unclear'], c['not-run']))
    t = collections.Counter(r['verdict'] for r in results)
    print('%-24s %5d %5d %7d %7d' % ('all', t['still'], t['fixed'], t['unclear'], t['not-run']))
    if a.json:
        json.dump({'lci': a.lci, 'results': results}, open(a.json, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return 0


if __name__ == '__main__':
    sys.exit(main())
