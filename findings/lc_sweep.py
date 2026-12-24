#!/usr/bin/env python3
"""LC sweep: every stored fixture against its stored GitHub run, with one lci build (Linux only).

lc_sweep.py index                    read heads.txt, runs.json, issues.json in $LC_WORK; write findings/lc_index.json
lc_sweep.py order                    print the order of the sweep
lc_sweep.py run <seconds> [fx...]    go on with the sweep (state: $LC_WORK/res.jsonl) for <seconds>, or run the named fixtures
lc_sweep.py one <mode> <fx>...       mode: isolate | shared | hosted | old | oldshared; prints the differences, no state
Env: LC_WORK (own scratch folder), LCI_OLD (build 5b2d0a9), LCI (default: lci on PATH). One lci at a time, 120 s for each.
Every clone goes through the safety filter again before lci starts: this host is shared and steps run as root.
"""
import collections, fcntl, json, os, random, re, shutil, signal, subprocess, sys, time
import concurrent.futures as cf
sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D, linux_host as H, local as L  # noqa: E402
W = os.path.realpath(os.environ['LC_WORK'])
URL = 'https://github.com/' + D.REPO
FIRST = ['mh', 'nu', 'pn', 'mo', 'nx', 'ni', 'mm', 'mb', 'ma', 'mu']
IMAGES = {'alpine:3.20', 'busybox:1.36', 'busybox:1.37', 'debian:12-slim', 'nginx:1.27-alpine', 'nginx:alpine', 'node:22-alpine', 'postgres:16-alpine',
          'postgres:17-alpine', 'python:3.12-alpine', 'python:3.12-slim', 'redis:7', 'redis:7-alpine', 'ubuntu:24.04', 'node:20-bookworm', 'mariadb:11'}

# --- safety filter: what is unclear stays out ---------------------------------------------------------------------
BAD = [
    ('system', r'\bsudo\b|\bapt(-get|-key|-cache)?\b|\bdpkg\b|\bsnap\b|systemctl|\bservice \w+ (re)?start|user(add|del|mod)|group(add|del)|adduser|\bu?mount\b|swap(off|on)|\bsysctl\b|\bmodprobe\b|iptables|\bnft\b|crontab|chroot|unshare|nsenter|'
               r'\bsu -|\brunuser\b|loginctl|losetup|mkfs|\bmknod\b|\bip (link|addr|netns|route)|update-alternatives|\bpasswd\b|setcap|\bchattr\b|\bldconfig\b|\binstall-[a-z]+\.sh|debconf|\bbrew\b|\bdate -s|hostnamectl|timedatectl|locale-gen|\bipc(mk|rm|s)\b|\bnvm\b'),
    ('docker', r'docker[ \w-]*(prune|rmi|\brm\b|kill|stop|restart|login|push|\brun\b|\bpull\b|compose|build)|--privileged|docker\.sock|--network[ =]host|--pid|--cap-add|\bpodman\b'),
    ('global install', r'npm[^\n|;&]* (-g|--global|--location[ =]global)\b|(pnpm|bun|yarn)[^\n|;&]* (-g|--global|global)\b|yarn (global|link)|npm link|corepack|\bgem\b|cargo[^\n]*install|rustup|rust-toolchain|toolchain\.toml|pipx|zef |cpanm?\b|luarocks|opam|'
                       r'ghcup|stack setup|sdk install|dotnet tool|go install|make install|\bprefix[ =]/|--break-system|easy_install|ensurepip|npm config|cabal install|composer global|Pkg\.add|install\.packages|playwright|puppeteer|cypress'),
    ('processes', r'\bp?kill(all|pg)?\b|\bkill\b|tmux|\bscreen\b|setsid|nohup|disown|\btrap\b|SIG[A-Z]{3,}|signal|daemon|&\s*$|&\s*\n|\bcoproc\b|renice|ulimit|\bprlimit|cgroup|oom|subprocess\.Popen|detached|os\.fork|ssh|socat|reboot|shutdown|poweroff|inotify'),
    ('size or time', r"""fallocate|truncate -s|\bdd\b|(?<!echo )(?<![\w"'-])yes( [\w"']+)? *\|(?!\|)|/dev/(zero|full|u?random|shm|mem|sd|tcp|udp|tty|pts)|while (true|:|sleep)|sleep [0-9]{2,}|sleep [4-9]\b|seq( -\S+)*( 1)? \d{5,}|\{1\.\.\d{5,}\}|timeout-minutes: *['"]?([012]\b|-|\.)|timeout [0-9]|head -c *\d{6,}|\* *\d{6,}|range\(\d{6,}|mkfifo|bigfile|:\(\)"""),
    ('git config', r'git config[^\n]*--(system|global)[^\n]*(credential|insteadOf)|git config[^\n]*--system|git push|\bgit remote set-url|git send|\bgh (api|pr|issue|release|run|workflow|auth|repo|secret|variable|cache|gist)\b|api\.github\.com|GITHUB_API_URL|createRelease|\blci\b *(push|post|cache|tools|uninstall|update|run|install|setup|init)'),
    ('network', r'\b(curl|wget|nc|ncat|telnet|ftp|rsync|scp)\b|https?\.get|urlopen|requests\.(get|post)|--registry|npmmirror|verdaccio|npm publish|twine|ngrok'),
    ('secrets', r'toJSON\( *secrets|LCI_|AGENT_TOOLS|RUNNER_TOOL_CACHE|runner\.tool_cache|\btoolcache\b|GH_TOKEN|id-token|environment:|DOCKER_HOST'),
    ('other tools', r'\b(gradle|gradlew|mvnw?|mvn|bazel|sbt|julia|swift|ghc|cabal|stack|elixir|mix|erlang|rebar3|php|composer|ruby|bundle|perl6|raku|lua|nix|zig|crystal|dotnet|msbuild|pwsh|powershell|terraform|helm|kubectl|kind|aws|az|gcloud|emcc|flutter|dart|R -e|Rscript|conda|mamba|pixi|ocaml|scala|kotlinc?|lein|clojure|ansible|packer|vagrant|vcpkg|conan)\b'),
    ('removes files', r'rm -[a-zA-Z]*[rR][a-zA-Z]* +["\']?(/|~|\$\{?(HOME|RUNNER|TMPDIR|GITHUB_WORKSPACE|\{)|\.\.|\*)|rm -[a-zA-Z]*[rR][a-zA-Z]* +["\']?\$|chmod -R|chown|\bfind (/|~|\$)|git clean|rmtree|rmSync|removeAll|rimraf|shred|mv ["\']?(/|~|\.\./)|ln -s[a-z]* +["\']?(/|~|\.\.|\$)|--preserve-root|os\.(remove|unlink|chmod)|\.\./\.\./\.\.|cd +(/|~|\.\.|-|\$\{?HOME)|\bcd *$'),
    ('eval of env', r'eval .*\$|\bxargs\b|base64 -d|printf %b .*\| *(ba)?sh|\| *(ba)?sh\b|curl .*sh'),
]
BAD = [(n, re.compile(p, re.I | re.M) if n not in ('processes',) else re.compile(p, re.M)) for n, p in BAD]
OKPATH = re.compile(r'^/(dev/(null|stdout|stderr|stdin|fd(/.*)?)|usr/bin/(env|bash|sh|python3?|node|git|jq|tr|printf|true|false|cat)|bin/(sh|bash|true|false|echo|cat|ls)|github/(workspace|home|workflow|file_commands)(/.*)?|__w(/.*)?|n|r|t)$')
ABS = re.compile(r'(?<![\w.$}\])/:~*<@%?!\\+^&=#-])/[A-Za-z_][\w.@+-]*(?:/[\w.@+*-]+)*')
ABS2 = re.compile(r'(?:[=:>]|\b(?:to|in|of) )["\']?(/(?:tmp|etc|usr|opt|var|home|root|srv|lib|boot|sys|proc|run|mnt|media|data|app|work|workspace|cache|dev|bin|sbin)\b(?:/[\w.@+*-]+)*)')
TEXT = 400000


def scan(d):
    """(reasons, images, tools) of a fixture tree. An empty reasons list lets it run."""
    why, imgs, tools, size, wf = set(), set(), set(), 0, []
    for r, ds, fs in os.walk(d):
        if '.git' in ds and r == d:
            ds.remove('.git')
        for x in ds + fs:
            p = os.path.join(r, x)
            if os.path.islink(p):
                t = os.readlink(p)
                if t.startswith('/') or not os.path.realpath(p).startswith(os.path.realpath(d) + os.sep):
                    why.add('link out of the tree')
        for x in fs:
            p = os.path.join(r, x); rel = os.path.relpath(p, d)
            if os.path.islink(p) or rel in ('difftest.json', '.gitattributes'):
                continue
            size += os.path.getsize(p)
            if size > TEXT:
                return ['large'], [], []
            t = open(p, 'rb').read().decode('utf-8', 'replace')
            if x in ('package-lock.json', 'pnpm-lock.yaml', 'yarn.lock', 'go.sum', 'uv.lock', 'poetry.lock', 'Cargo.lock'):
                continue
            if rel in ('.lci.yml', '.lci.yaml'):
                why.add('has .lci.yml')
            inwf = rel.startswith('.github/workflows/') and rel.endswith(('.yml', '.yaml'))
            if inwf:
                wf.append(t)
            for n, p2 in BAD:
                m = p2.search(t)
                if m:
                    why.add(n + ': ' + ' '.join(m.group(0).split())[:40])
            for m in list(ABS.finditer(t)) + list(ABS2.finditer(t)):
                q = m.group(1) if m.re is ABS2 else m.group(0)
                if not OKPATH.match(q) and not (rel.endswith(('.md', '.txt')) and x.lower().startswith('readme')):
                    why.add('path: ' + q[:40])
            if rel.lower().endswith('dockerfile') or 'docker://' in t:
                tools.add('docker')
                imgs.update(re.findall(r'^\s*FROM +(\S+)', t, re.M | re.I)); imgs.update(re.findall(r'docker://([\w./:-]+)', t))
            if inwf or x in ('action.yml', 'action.yaml'):
                imgs.update(re.findall(r'^\s*(?:image|container): *["\']?([\w./:-]+)', t, re.M))
                for u in re.findall(r'uses: *["\']?([^\s"\'#]+)', t):
                    if u.startswith(('./', 'docker://', '$')) or u == '.':
                        continue
                    a = u.split('@')[0]
                    if not re.match(r'(?i)actions/(checkout|cache(/\w+)?|upload-artifact|download-artifact|setup-(node|python|go))$|(astral-sh/setup-uv|oven-sh/setup-bun|denoland/setup-deno)$', a):
                        why.add('action: ' + u[:50])
                    elif '/setup-' in a:
                        tools.add(a.split('/setup-')[1].lower())
                if re.search(r'services:|container:', t):
                    tools.add('docker')
            if re.search(r'\bpip3?\b|python3? -m (pip|venv)|\buvx?\b', t) and x.endswith(('.yml', '.yaml', '.sh', 'Makefile', '.json', '.py', '.toml')) and not re.search(r'setup-(python|uv)|venv', t):
                why.add('pip without setup-python')
    if not wf:
        why.add('no workflow')
    elif not re.search(r'ubuntu|\blinux\b|\$\{\{', '\n'.join(wf)):
        why.add('no Linux job')
    imgs = {i.replace('docker.io/library/', '') for i in imgs if not i.startswith(('Dockerfile', './', '../', 'scratch', '$')) and i not in ('Dockerfile', 'scratch', 'image', '')}
    if imgs - IMAGES:
        why.add('image: ' + ' '.join(sorted(imgs - IMAGES))[:80])
    a = D_cfg(d).get('lci_args', [])
    if set(x for x in a if not x.isdigit()) - {'--parallel', '--isolate'}:
        why.add('lci_args: ' + ' '.join(a)[:60])
    return sorted(why), sorted(imgs), sorted(tools)


def D_cfg(d):
    p = os.path.join(d, 'difftest.json')
    try:
        return json.load(open(p)) if os.path.exists(p) else {}
    except ValueError:
        return {}


def index():
    heads = {}
    for l in open(os.path.join(W, 'heads.txt')):
        s, b = l.rstrip('\n').split('\t')
        heads[b[len('refs/heads/'):]] = s
    by = collections.defaultdict(list)
    for i, r in json.load(open(os.path.join(W, 'runs.json'))).items():
        if r[2] == 'push' and r[4] == 'completed':
            by[r[1], r[0]].append(int(i))
    iss = json.load(open(os.path.join(W, 'issues.json')))
    mention = collections.defaultdict(list)
    names = set(os.listdir(os.path.join(ROOT, 'fixtures')))
    for x in iss:
        for t in set(re.findall(r'[a-z]{1,2}-[A-Za-z0-9_.-]+', x['b'])):
            t = t.rstrip('.')
            if t in names:
                mention[t].append(x['n'])
    out = {}
    for n in sorted(names):
        b = 'fx/' + n
        why, imgs, tools = scan(os.path.join(ROOT, 'fixtures', n))
        s = heads.get(b)
        runs = sorted(by.get((b, s), []))
        if not s:
            why = ['no branch'] + why
        elif not runs:
            why = ['no push run on GitHub'] + why
        out[n] = {'sha': s and s[:12], 'runs': runs, 'images': imgs, 'tools': tools, 'issues': sorted(mention.get(n, [])), 'why_not': why[:3]}
    with open(os.path.join(ROOT, 'findings', 'lc_index.json'), 'w') as f:
        f.write('{\n' + ',\n'.join(json.dumps(k) + ': ' + json.dumps({a: b for a, b in v.items() if b}) for k, v in out.items()) + '\n}\n')
    c = collections.Counter((v['why_not'] or ['RUN'])[0].split(':')[0] for v in out.values())
    print(len(out), c.most_common())


def order():
    ix = json.load(open(os.path.join(ROOT, 'findings', 'lc_index.json')))
    ok = [n for n, v in ix.items() if not v.get('why_not')]
    a = [n for p in FIRST for n in ok if n.split('-')[0] == p]
    rest = [n for n in ok if n not in set(a)]
    random.Random(1383).shuffle(rest)
    return a + rest, ix


# --- GitHub side --------------------------------------------------------------------------------------------------
LEVEL = {'failure': 'error', 'warning': 'warning', 'notice': 'notice'}


def api(path, raw=False):
    for k in range(3):
        r = subprocess.run(['gh', 'api', path], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode('utf-8', 'replace') if raw else json.loads(r.stdout)
        if b'404' in r.stderr or b'410' in r.stderr:
            return '' if raw else None
        time.sleep(3)
    raise RuntimeError('api ' + path + r.stderr.decode()[-200:])


RUNS = {}


def ghrun(fx, rid):
    if not RUNS:
        RUNS.update(json.load(open(os.path.join(W, 'runs.json'))))
    r = RUNS[str(rid)]
    page, jobs = 1, []
    while True:
        j = api(f'repos/{D.REPO}/actions/runs/{rid}/jobs?per_page=100&filter=latest&page={page}')['jobs']
        jobs += j
        if len(j) < 100:
            break
        page += 1
    o = {'id': rid, 'wf': os.path.basename(r[3]), 'c': r[5], 'jobs': []}

    def one(j):
        g = {'name': j['name'], 'c': j['conclusion'], 'os': D.job_os(j.get('labels') or []), 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []], 'mk': {}, 'ec': [], 'ann': []}
        if j['conclusion'] in ('skipped', None) or g['os'] != 'linux':
            return g
        lp = os.path.join(ROOT, 'out', fx, 'gh-%d.log' % j['id'])
        log = open(lp, encoding='utf-8', errors='replace').read() if os.path.exists(lp) and os.path.getsize(lp) else api(f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs', raw=True)
        g['nolog'] = not log
        for line in log.split('\n'):
            line = D.TS.sub('', line.rstrip('\r'))
            m = D.MARK.match(line)
            if m:
                g['mk'][m.group(1)] = m.group(2)
            m = D.EXIT.search(line)
            if m:
                g['ec'].append(int(m.group(1)))
        for a in api(f'repos/{D.REPO}/check-runs/{j["id"]}/annotations?per_page=100') or []:
            f = a.get('path') or ''
            f = '' if f == '.github' else f
            g['ann'].append([LEVEL.get(a['annotation_level'], a['annotation_level']), a['message'] or '', a.get('title') or '', f, (a.get('start_line') or 0) if f else 0])
        return g
    with cf.ThreadPoolExecutor(4) as ex:
        o['jobs'] = list(ex.map(one, jobs))
    return o


def github(fx, runs):
    c = os.path.join(W, 'gh', fx + '.json')
    if os.path.exists(c):
        return json.load(open(c))
    with cf.ThreadPoolExecutor(8) as ex:
        out = list(ex.map(lambda r: ghrun(fx, r), runs))
    json.dump(out, open(c + '.tmp', 'w'))
    os.rename(c + '.tmp', c)
    return out


# --- lci side -----------------------------------------------------------------------------------------------------
def own(p):
    q = os.path.realpath(p)
    if not q.startswith(W + os.sep) or os.path.basename(W) != 'lc':
        raise RuntimeError('not mine: ' + q)
    return q


def wipe(p):
    if os.path.lexists(p):
        shutil.rmtree(own(p), ignore_errors=True)


def leftovers(tag):
    """Stop processes that a run left behind: only those whose TMPDIR is the one of this run."""
    n = 0
    for p in os.listdir('/proc'):
        if p.isdigit() and int(p) != os.getpid():
            try:
                e = open(f'/proc/{p}/environ', 'rb').read().split(b'\0')
            except OSError:
                continue
            if b'TMPDIR=' + tag.encode() in e:
                try:
                    os.kill(int(p), signal.SIGKILL); n += 1
                except OSError:
                    pass
    return n


MODES = {'isolate': (None, ['--isolate', '--parallel', '2']), 'shared': (None, []), 'hosted': (None, ['--hosted']),
         'old': ('old', ['--isolate', '--parallel', '2']), 'oldshared': ('old', [])}


def lci(*a, **k):
    with open(os.path.join(W, 'sweep.lock'), 'w') as f:  # one lci of this child at a time
        fcntl.flock(f, fcntl.LOCK_EX)
        return lci1(*a, **k)


def marks(t):  # L.markers_from splits also at \\v and \\f
    return {m.group(1): m.group(2) for m in (D.MARK.match(x.rstrip('\r')) for x in t.split('\n')) if m}


def lci1(fx, sha, mode='isolate', limit=120, keep=False):
    d = os.path.join(W, 'work', 'r%d' % os.getpid())
    wipe(d)
    w, home, tmp = d + '/' + fx, d + '/home', d + '/tmp'
    os.makedirs(home), os.makedirs(tmp)
    os.environ['DT_HOME'] = home
    env = H.clean_env()
    env.pop('DIFFTEST_WORK', None), env.pop('LC_WORK', None), env.pop('LCI_OLD', None), env.pop('DT_HOME', None)
    env.update(TMPDIR=tmp, LCI_TOOL_CACHE=os.path.join(W, 'tools'), GRADLE_USER_HOME=home + '/.gradle')
    if env.get('JAVA_TOOL_OPTIONS'):
        env['JAVA_TOOL_OPTIONS'] += ' -Duser.home=' + home
    b = 'fx/' + fx
    subprocess.run(['git', 'clone', '-q', '--single-branch', '--branch', b, URL, w], check=True, env=env, capture_output=True, timeout=100)
    g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=env, capture_output=True, text=True).stdout.strip()
    if sha and not g('rev-parse', 'HEAD').startswith(sha):
        raise RuntimeError('branch moved')
    why = scan(w)[0]
    if why:
        raise RuntimeError('filter: ' + '; '.join(why[:3]))
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], capture_output=True, env=env)
    g('update-ref', '-d', 'refs/remotes/origin/' + b)
    skip = [l.split(' ', 1)[0] for l in g('log', '--first-parent', '--format=%H %s').split('\n')[1:] if '[skip ci]' in l or '[ci skip]' in l]
    if skip:  # the branch was pushed before with this commit: the push range of the GitHub run starts there
        g('update-ref', 'refs/remotes/origin/' + b, skip[0])
    drop = [f for f in os.environ.get('LC_DROP', '').split() if os.path.exists(w + '/.github/workflows/' + f)]
    if drop:  # the good files beside files that GitHub refuses
        g('-c', 'user.name=difftest', '-c', 'user.email=difftest@example.invalid', 'rm', '-q', *['.github/workflows/' + f for f in drop])
        g('-c', 'user.name=difftest', '-c', 'user.email=difftest@example.invalid', 'commit', '-q', '-m', 'without the refused files')
    exe, args = MODES[mode]
    exe = os.environ['LCI_OLD'] if exe else os.environ.get('LCI', 'lci')
    t0 = time.time()
    with open(d + '/out', 'wb') as so, open(d + '/err', 'wb') as se:
        p = subprocess.Popen([exe, 'run', '--json', '--os-policy', 'strict', '--no-cache'] + args, cwd=w, env=env, stdin=subprocess.DEVNULL, stdout=so, stderr=se, start_new_session=True)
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
        j = json.load(open(d + '/out', encoding='utf-8', errors='replace'))
        if j.get('error') and j['error'].get('code') != 'run.job_failed' and not res['err']:
            res['err'] = json.dumps(j['error'])[:600]
        r = j.get('result') or {}
        ld = r.get('log_dir') or ''
        full = json.load(open(ld + '/result.json', encoding='utf-8')) if ld and os.path.exists(ld + '/result.json') else r
        res['gaps'] = [str(x)[:200] for x in full.get('gaps') or []][:10]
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
                        o['mk'].update(marks(open(q, encoding="utf-8", errors="replace", newline="").read()))
                res['jobs'].append(o)
    except ValueError:
        res['err'] = res['err'] or 'bad json: ' + open(d + '/out', errors='replace').read()[-300:] + open(d + '/err', errors='replace').read()[-300:]
    res['left'] = leftovers(tmp)
    t = json.dumps(res)
    for a, b in ((r'[^\s"\'|,;:=()<>]*/dt/lc/work/r\d+/tmp/lci-slots/[0-9a-f]+/w/' + re.escape(fx), 'WS'), (re.escape(w), 'WS'), (re.escape(home), '~'), (re.escape(d), 'RUN')):
        t = re.sub(a, b, t)
    res = json.loads(t)
    if not keep:
        wipe(d)
    return res


NOISE = re.compile(r'^(Process completed with exit code|Node\.js \d+ is deprecated|Node\.js \d+ actions are deprecated|Restore cache failed|[Ff]ailed to restore|Failed to (save|restore)|Cache (save|restore)|The .* image|ubuntu-latest|This request has been automatically)')


def sortjson(t):  # sorts the keys of each JSON object in t
    dec, r, i = json.JSONDecoder(), [], 0
    while i < len(t):
        if t[i] in '{[':
            try:
                v, i = dec.raw_decode(t, i)
                r.append(json.dumps(v, sort_keys=True))
                continue
            except ValueError:
                pass
        r.append(t[i])
        i += 1
    return ''.join(r)


def compare(fx, gh, lc, ign):
    out = []
    if lc['err']:
        out.append(['lci', '', lc['err'][:400]])
    A, B = collections.defaultdict(list), collections.defaultdict(list)
    ok = {r['wf'] for r in gh if r['jobs']}
    out += [['refused', f, 'GitHub runs this file; lci: ' + m] for f, m in lc.get('invalid', []) if f in ok]
    # files without a job on both sides: a file that only one side refuses
    seen = {r['wf'] for r in gh}
    out += [['refused0', f, 'no GitHub run for this file; lci: ' + m] for f, m in lc.get('invalid', []) if f not in seen]
    if 'invalid' in lc and not lc['err']:
        inv = {f for f, _ in lc['invalid']} | {j['wf'] for j in lc['jobs']}
        out += [['green0', r['wf'], 'GitHub run %s without jobs; lci says nothing' % r['c']] for r in gh if not r['jobs'] and r['c'] in ('failure', 'startup_failure') and r['wf'] not in inv]
    for r in gh:
        if not r['jobs'] and r['c'] != 'success' and any(j['wf'] == r['wf'] for j in lc['jobs']):
            out.append(['nojobs', r['wf'], 'GitHub run %s without jobs; lci: %s' % (r['c'], sorted({j['c'] for j in lc['jobs'] if j['wf'] == r['wf']}))])
        for j in r['jobs']:
            A[r['wf'], j['name']].append(j)
    for j in lc['jobs']:
        B[j['wf'], j['name']].append(j)
    bad = {r['wf'] for r in gh if not r['jobs']}
    call = set()  # GitHub lists no job for a caller
    for w, n in A:
        q = n.split(' / ')
        call |= {(w, ' / '.join(q[:i])) for i in range(1, len(q))} | {(w, re.sub(r' \([^()]*\)', '', ' / '.join(q[:i]))) for i in range(1, len(q))}
    base = lambda k: (k[0], re.sub(r' ?\$\{\{.*?\}\}| \([^()]*\)', '', k[1]).strip())  # names that lci cannot expand (#886, #204): pair the jobs all the same
    ga, gb = collections.defaultdict(list), collections.defaultdict(list)
    for k in A:
        if k not in B:
            ga[base(k)] += [(k, x) for x in A[k] if x['os'] == 'linux']
    for k in B:
        if k not in A:
            gb[base(k)] += [(k, x) for x in B[k] if (x['steps'] or k not in call) and not (x['c'] == 'skipped' and 'os-mismatch' in x['r'])]
    for q in set(ga) & set(gb):
        if ga[q] and len(ga[q]) == len(gb[q]):
            out.append(['name', q[0] + '/' + q[1], 'GH=%s lci=%s' % ([k[1] for k, _ in ga[q]][:4], [k[1] for k, _ in gb[q]][:4])])
            for (k, x), (l, y) in zip(ga[q], gb[q]):
                A.pop(k, None), B.pop(l, None)
            A[q[0], q[1] + ' <>'] = [x for _, x in ga[q]]; B[q[0], q[1] + ' <>'] = [y for _, y in gb[q]]
    for k in sorted(set(A) | set(B)):
        a, b = A.get(k, []), B.get(k, [])
        n = k[0] + '/' + k[1]
        a = [x for x in a if x['os'] == 'linux' or x['c'] == 'skipped']
        b = [x for x in b if len(b) == len(a) or not (x['c'] == 'skipped' and 'os-mismatch' in x['r'])]
        if not a:
            for x in b:
                if k not in A and k[0] not in bad and k not in call and (k[0], re.sub(r' \([^()]*\)', '', k[1])) not in call and not (x['c'] == 'skipped' and 'os' in x['r']):
                    out.append(['only-lci', n, x['c'] + ' ' + x['r'][:160]])
            continue
        if len(a) != len(b):
            out.append(['only-gh' if len(a) > len(b) else 'only-lci', n, '%s / %s' % ([x['c'] for x in a], [x['c'] for x in b])])
        for g, l in match(a, b):
            if g['c'] != l['c']:
                out.append(['job', n, 'GH=%s lci=%s %s' % (g['c'], l['c'], l['r'][:200])])
            gs = [s for s in g['steps'] if not D.SKIP_GH_STEPS.match(s[0])]
            ls = [s for s in l['steps'] if not D.SKIP_GH_STEPS.match(s[0] or '')]
            if [s[1] for s in gs] != [s[1] for s in ls]:
                if len(gs) != len(ls):
                    out.append(['steps', n, 'number GH=%d lci=%d: %s / %s' % (len(gs), len(ls), [s[0][:30] + ':' + str(s[1]) for s in gs][:12], [str(s[0])[:30] + ':' + s[1] for s in ls][:12])])
                else:
                    out.append(['steps', n, '; '.join('%s GH=%s lci=%s %s' % (x[0][:50], x[1], y[1], y[2][:160]) for x, y in zip(gs, ls) if x[1] != y[1])[:500]])
            if g['ec'] != l['ec'] and not g.get('nolog'):
                out.append(['exit', n, 'GH=%s lci=%s' % (g['ec'], l['ec'])])
            for m in sorted(set(g['mk']) | set(l['mk'])):
                if g.get('nolog') or any(x.search(m) for x in ign):
                    continue
                x, y = g['mk'].get(m), l['mk'].get(m)
                if x != y and x and y and sortjson(x) == sortjson(y):  # order of keys: ADR 0117
                    continue
                if x != y:
                    out.append(['marker', n, '%s GH=%r lci=%r' % (m, x and x[:900], y and y[:900])])
            ws = lambda t: re.sub(r'/home/runner/work/lci-difftest/lci-difftest|/__w/lci-difftest/lci-difftest|/github/workspace', 'WS', t).strip()[:300]
            norm = lambda v: collections.Counter((x[0], ws(x[1]), x[2], x[3], x[4]) for x in v if not NOISE.match(x[1]))
            x, y = norm(g['ann']), norm(l['ann'])
            lv = lambda c: collections.Counter(q[0] for q in c.elements())
            t = 'anntext' if lv(x) == lv(y) else 'ann'
            for q in x - y:
                out.append([t, n, 'only GH ' + repr(q)[:300]])
            for q in y - x:
                out.append([t, n, 'only lci ' + repr(q)[:300]])
    return out


def match(a, b):
    """Pair jobs of one name: the order of same-named jobs is not the same on both sides."""
    b, out = list(b), []
    for g in a:
        if not b:
            break
        i = max(range(len(b)), key=lambda i: (sum(b[i]['mk'].get(m) == v for m, v in g['mk'].items()) - sum(m not in g['mk'] for m in b[i]['mk']) + 3 * (b[i]['c'] == g['c']), -i))
        out.append((g, b.pop(i)))
    return out


def ignores(fx):
    return [re.compile(x) for x in D.GLOBAL_IGNORE + D_cfg(os.path.join(ROOT, 'fixtures', fx)).get('ignore_markers', [])]


def du(p):
    return int(subprocess.run(['du', '-sm', p], capture_output=True, text=True).stdout.split()[0])


def run(secs, names):
    all_, ix = order()
    st = os.path.join(W, 'res.jsonl')
    done = {json.loads(l)['fx'] for l in open(st)} if os.path.exists(st) else set()
    for x in os.listdir(os.path.join(W, 'work')):  # a driver that was stopped
        leftovers(os.path.join(W, 'work', x, 'tmp')), wipe(os.path.join(W, 'work', x))
    todo = names or [n for n in all_ if n not in done]
    end = time.time() + secs
    with cf.ThreadPoolExecutor(4) as ex:
        futs = {}
        for i, fx in enumerate(todo):
            if time.time() > end:
                break
            for q in todo[i:i + 10]:
                if q not in futs:
                    futs[q] = ex.submit(github, q, ix[q]['runs'])
            o = {'fx': fx}
            try:
                gh = futs[fx].result()
                if sum(len(x['jobs']) for x in gh) > 130:
                    raise RuntimeError('too many jobs for the time limit')
                r = lci(fx, ix[fx]['sha'])
                json.dump(r, open(os.path.join(W, 'res', fx + '.json'), 'w'))
                o.update(s=r['s'], jobs=sum(len(x['jobs']) for x in gh), left=r['left'], d=compare(fx, gh, r, ignores(fx)), gaps=r['gaps'][:3])
            except Exception as e:
                o['skip'] = (repr(e) + ' ' + str((getattr(e, 'stderr', b'') or b'')[-200:]))[:400]
            with open(st, 'a') as f:
                f.write(json.dumps(o) + '\n')
            print(time.strftime('%H:%M:%S'), i, fx, o.get('s'), o.get('skip') or len(o['d']), flush=True)
            if i % 5 == 0:
                if os.path.isdir(W + '/tools') and du(W + '/tools') > 450:
                    wipe(W + '/tools')
                if du(W) > 900:
                    raise SystemExit('disk')
        for f in futs.values():
            f.cancel()


def diff(names):
    """All stored results again through compare()."""
    ix = json.load(open(os.path.join(ROOT, 'findings', 'lc_index.json')))
    out = {}
    for f in sorted(os.listdir(os.path.join(W, 'res'))):
        fx = f[:-5]
        if not names or fx in names:
            gh = github(fx, ix[fx]['runs'])
            old = os.path.join(ROOT, 'out', fx, 'linux.json')  # a run of an earlier child with the same build, already read by them
            if os.path.exists(old):
                o = json.load(open(old, encoding='utf-8'))
                old = {'err': json.dumps(o['error'])[:400] if o.get('error') and not (isinstance(o['error'], dict) and o['error'].get('code') == 'run.job_failed') else None,
                       'jobs': [{'wf': k.split('/')[0], 'name': k.split('/', 1)[1], 'c': j['conclusion'], 'r': j.get('reason') or '', 'steps': j['steps'], 'mk': j['markers'], 'ec': j['exit_codes'], 'ann': []} for k, j in o['jobs'].items()]}
                old = [[x[0], x[1], x[2].split(' GH=')[0] if x[0] == 'marker' else ''] for x in compare(fx, gh, old, ignores(fx)) if x[0] not in ('ann', 'anntext')]
            else:
                old = None
            out[fx] = {'old': old, 'd': compare(fx, gh, json.load(open(os.path.join(W, 'res', f))), ignores(fx)), 'iss': ix[fx].get('issues', []), 'runs': ix[fx]['runs'], 'jobs': sum(len(x['jobs']) for x in gh)}
    json.dump(out, open(os.path.join(W, 'diff.json'), 'w'))
    return out


def one(mode, names):
    ix = json.load(open(os.path.join(ROOT, 'findings', 'lc_index.json')))
    for fx in names:
        v = ix.get(fx) or {}
        gh = github(fx, v.get('runs') or [])
        r = lci(fx, None, mode, keep='KEEP' in os.environ)
        print('##', mode, fx, r['s'], 'exit', r['exit'], 'left', r['left'])
        for d in compare(fx, gh, r, ignores(fx)):
            print('  ', *d)
        sys.stdout.flush()


def good(names):
    ix = json.load(open(os.path.join(ROOT, 'findings', 'lc_index.json')))
    for fx in names:
        gh = github(fx, (ix.get(fx) or {}).get('runs') or [])
        bad = {r['wf'] for r in gh if not r['jobs']}
        gh = [r for r in gh if r['jobs'] and r['wf'] not in bad]
        if not gh:
            print('##', fx, 'no other file')
            continue
        os.environ['LC_DROP'] = ' '.join(sorted(bad))
        r = lci(fx, None, 'isolate')
        print('##', fx, 'without', len(bad), 'files:', len(gh), 'GitHub runs, exit', r['exit'])
        for d in compare(fx, gh, r, ignores(fx)):
            print('  ', *d)
        sys.stdout.flush()


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'good':  # repeat without the files that GitHub refuses (one refused file can stop the whole lci run)
        good(sys.argv[2:])
    elif c == 'index':
        index()
    elif c == 'order':
        print(' '.join(order()[0]))
    elif c == 'run':
        run(int(sys.argv[2]), sys.argv[3:])
    elif c == 'diff':
        print(len(diff(sys.argv[2:])))
    elif c == 'one':
        one(sys.argv[2], sys.argv[3:])
