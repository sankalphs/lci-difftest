#!/usr/bin/env python3
"""AL: guesses about special situations, each one run on two builds of lci and compared fact by fact (Linux only).

  al_guess.py list | run <case,...|all> [-v] [-n <times>]
Environment: AL (own work folder, required), AL_NEW and AL_OLD (the two lci binaries), AL_ONLY=new|old for one build.
A case makes a repository, runs lci one or more times and notes facts: exit code, jobs, legs, DIFF:: lines, warnings, files.
Every run has a private HOME, TMPDIR, caches and state below $AL/g/<case>-<build>. One lci at a time, but for the cases that say so.
"""
import hashlib, json, os, re, shutil, signal, subprocess, sys, time
AL = os.path.realpath(os.environ['AL']); BIN = {'new': os.environ['AL_NEW'], 'old': os.environ['AL_OLD']}
V = '-v' in sys.argv
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^AWS_|^GH_|^GITHUB_|^LCI|^AL_(NEW|OLD|ONLY)|^GIT_', re.I)
CO = '      - uses: actions/checkout@v5\n'


def rmtree(p):
    q = os.path.realpath(p); assert q.startswith(AL + '/g/') and len(q) > len(AL) + 4, q
    for r, ds, fs in os.walk(q):
        try: os.chmod(r, 0o700)
        except OSError: pass
    shutil.rmtree(q, ignore_errors=True)


def job(n, run, head='', co=CO, **k):
    ind = ''.join('          ' + l + '\n' for l in run.strip('\n').split('\n'))
    return f'  {n}:\n{head}    runs-on: ubuntu-latest\n    timeout-minutes: 3\n    steps:\n{co}      - run: |\n{ind}'


class C:
    def __init__(s, name, build):
        s.name, s.build, s.bin = name, build, BIN[build]; s.d = f'{AL}/g/{name}-{build}'
        if os.path.lexists(s.d): rmtree(s.d)
        s.R = s.d + '/repo'; s.facts = {}; s.n = 0; s.t = 1700000000; s.raw = []
        for x in ('repo', 'home', 't'): os.makedirs(f'{s.d}/{x}')
        open(s.d + '/home/.gitconfig', 'w').write('[user]\n\tname = Dev\n\temail = dev@example.invalid\n[init]\n\tdefaultBranch = main\n[advice]\n\tdetachedHead = false\n[protocol "file"]\n\tallow = always\n')
        h = s.d + '/home'
        s.env = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
        s.env.update(HOME=h, TMPDIR=s.d + '/t', XDG_CACHE_HOME=h + '/.cache', LCI_TOOL_CACHE=AL + '/tc', RUSTUP_HOME=h + '/ru', CARGO_HOME=h + '/ca', LANG='C.UTF-8', PATH=os.environ.get('AL_GITALL', '') + ':' * ('AL_GITALL' in os.environ) + os.environ['PATH'], GIT_CONFIG_NOSYSTEM='1', LCI_DOCKER='0',
                     GIT_TERMINAL_PROMPT='0', JAVA_TOOL_OPTIONS='-Duser.home=' + h)

    def write(s, files, d=None):
        for p, t in files.items():
            q = f'{d or s.R}/{p}'; os.makedirs(os.path.dirname(q), exist_ok=True); open(q, 'wb').write(t if isinstance(t, bytes) else t.encode())

    def sh(s, c, d=None, ok=True, env=None, t=60):
        s.t += 60; e = dict(s.env, GIT_AUTHOR_DATE=f'{s.t} +0000', GIT_COMMITTER_DATE=f'{s.t} +0000', **(env or {}))
        r = subprocess.run(['bash', '-c', 'umask 022; ' + c], cwd=d or s.R, env=e, capture_output=True, text=True, errors='replace', timeout=t)
        if ok and r.returncode: raise RuntimeError(f'{c}: {r.stdout}{r.stderr}')
        return r.stdout

    def repo(s, files, init='git init -q -b main', origin='https://github.com/example/al.git'):
        s.sh(init); s.write(files)
        if origin: s.sh(f'git remote add origin {origin}')
        s.sh('git add -A && git commit -qm one')

    def norm(s, t):
        t = t.replace(s.d, '<D>'); t = re.sub(r'\d{8}T\d{6}Z-[0-9a-f]{4,}', '<run>', t); t = re.sub(r'lci-(tmp-|slots/)?[0-9a-zA-Z]{6,}', r'lci-\1<x>', t)
        t = t.replace('/lci-u0/', '/'); t = re.sub(r'\b\d+(\.\d+)?(ms|s)\b', '<t>', t); return re.sub(r'\b\d{11,20}\b', '<id>', t)

    def popen(s, a, d=None, env=None, **k): return subprocess.Popen([s.bin, *a], cwd=d or s.R, env=dict(s.env, **(env or {})), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace', start_new_session=True, umask=0o022, **k)

    def lci(s, *a, tag=None, d=None, env=None, t=100, p=None):
        """one lci run --json; the facts of its result"""
        s.n += 1; tag = tag or f'{s.n}:' + ' '.join(a); a = a or ('run',); p = p or s.popen([*a, '--json'], d, env)
        try: o, e = p.communicate(timeout=t)
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGTERM)
            try: p.communicate(timeout=20)
            except subprocess.TimeoutExpired: p.kill(); p.communicate()
            s.facts[tag] = 'TIMEOUT'; return {}
        try: j = json.loads(o)
        except ValueError: s.facts[tag] = ['NOJSON', p.returncode, s.norm((o + e)[-400:])]; return {}
        r = j.get('result') or {}; f = {'exit': p.returncode}
        if j.get('error'): f['error'] = s.norm(json.dumps([j['error'].get('code'), j['error'].get('message')]))[:500]
        ld = r.get('log_dir') or ''; full = json.load(open(ld + '/result.json')) if os.path.isfile(ld + '/result.json') else r
        for x in full.get('jobs') or []:
            if not isinstance(x, dict) or 'key' not in x: continue
            for l in x.get('legs') or [dict(name='-' + str(x.get('name')), status=x.get('status'), reason=x.get('reason'), steps=[])]:
                ms, st = [], []
                for z in l.get('steps') or []:
                    lp = os.path.join(ld, z.get('log') or '-'); tx = open(lp, errors='replace').read() if os.path.isfile(lp) else ''; s.raw.append((tag, x['key'], z.get('name'), tx))
                    ms += re.findall(r'^DIFF::(.*)$', tx, re.M); st.append(f"{(z.get('name') or '')[:40]}={z.get('conclusion')}")
                f[f"{x['key']}|{l.get('name')}"] = [l.get('status'), l.get('reason') or '', s.norm(l.get('error') or '')[:200], [s.norm(m) for m in ms], st]
        f['warn'] = [s.norm(w)[:260] for w in (r.get('warnings') or [])]; f['ann'] = [s.norm(json.dumps({k: v for k, v in x.items() if k in ('level', 'message', 'path', 'line')}, sort_keys=True))[:200] for x in full.get('annotations') or []]
        f['gaps'] = [g.get('id') for g in full.get('gaps') or []]
        s.facts[tag] = f; return r

    def note(s, k, v): s.facts[k] = s.norm(v) if isinstance(v, str) else v


CASES = {}
def case(f): CASES[f.__name__] = f; return f


def diff(a, b, p=''):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in list(a) + [k for k in b if k not in a]:
            if a.get(k) != b.get(k): out += diff(a.get(k), b.get(k), f'{p}/{k}')
        return out
    return [(p, a, b)] if a != b else []


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import al_cases  # noqa: F401
    if sys.argv[1] == 'list':
        for n, f in CASES.items(): print(n, '-', (f.__doc__ or '').strip())
        return
    names = list(CASES) if sys.argv[2] == 'all' else sys.argv[2].split(','); times = int(sys.argv[sys.argv.index('-n') + 1]) if '-n' in sys.argv else 1
    for n in names:
        for i in range(times):
            F = {}
            for b in [os.environ['AL_ONLY']] if 'AL_ONLY' in os.environ else ['new', 'old']:
                c = C(n, b)
                try: CASES[n](c)
                except Exception as e: c.facts['EXC'] = c.norm(f'{type(e).__name__} {e}')[:500]
                F[b] = c.facts
                if 'KEEP' not in os.environ: rmtree(c.d)
            D = diff(F.get('new'), F.get('old')) if len(F) == 2 else []
            print(f"## {n}: {'same' if not D else str(len(D)) + ' differences'}", flush=True)
            for p, x, y in D: print(f'   {p}\n      new {json.dumps(x, ensure_ascii=False)[:900]}\n      old {json.dumps(y, ensure_ascii=False)[:900]}', flush=True)
            bad = [k for k, v in (F.get('new') or F.get('old')).items() if isinstance(v, dict) and any(x in str(v.get('error')) for x in ('"usage.', '"config.'))]
            if bad: print('   refused by lci (a test of nothing?):', bad[:9], flush=True)
            if V:
                for k, v in (F.get('new') or F.get('old')).items(): print('   *', k, json.dumps(v, ensure_ascii=False)[:1500], flush=True)


if __name__ == '__main__':
    sys.modules['al_guess'] = sys.modules['__main__']; main()
