#!/usr/bin/env python3
"""MT sweep: stored fixtures with a GitHub result, run by lci with configurations that must only make it faster.

mt_sweep.py list [words]                 the fixtures that the safety filter lets through
mt_sweep.py run <shared|isolate> <from> <to>    per fixture: run, empty commit, run again; each job against GitHub
A difference that lci also has without a configuration (run then) is not printed. No push.
"""
import glob, json, os, re, shutil, subprocess, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mt_run as R  # noqa: E402
D, L = R.D, R.L
BAD = re.compile(r'sudo|apt|docker|container|services:|swapoff|corepack|yarn link|npm (-g|i -g|link)|install -g|--global|prune|/etc|/usr|/opt|/var|kill|reboot|shutdown|fallocate|ulimit|/dev/(mem|sd|full|zero)|'
                 r'TOOL_CACHE|AGENT_TOOLS|toolcache|windows|macos|git push|toJSON\(secrets|chmod -R|chown|mount|mkfifo|dd if|/proc|shm|crontab|systemctl|rm -rf (/|~|\$)|curl|wget|gradle|mvn|workflow_dispatch|yes \||'
                 r'setup-(go|node|python|java|dotnet|bun|uv|ruby)|dotnet|\bbun\b|cargo|rustup|pip3? install|\buvx?\b|while true|sleep [0-9]{2,}|nproc|SIG|trap|setsid|nohup|disown|playwright|cypress|lerna|cloud\.|xargs -P|ssh|gpg|npm publish|schedule:|self-hosted', re.I)
WANT = re.compile(r'matrix|npm ci|needs:|artifact|setup-|outputs:')


def fixtures():
    out = []
    for g in sorted(glob.glob(os.path.join(D.ROOT, 'out', '*', 'gh.json'))):
        n = g.split(os.sep)[-2]
        f = os.path.join(D.ROOT, 'fixtures', n)
        if n.startswith('mt-') or not os.path.isdir(f) or R.D.cfg(n).get('lci_args'):
            continue
        t, size = '', 0
        for r, _, fs in os.walk(f):
            for x in fs:
                p = os.path.join(r, x)
                if os.path.islink(p):
                    continue
                size += os.path.getsize(p)
                if size < 200000:
                    t += open(p, errors='replace').read() + '\n'
        if size >= 200000 or BAD.search(t) or not WANT.search(t) or '.lci.yml' in os.listdir(f):
            continue
        if not json.load(open(g)).get('jobs'):
            continue
        out.append(n)
    return out


def make(n, w):
    if os.path.exists(w):
        D.rmtree_rw(w)
    shutil.copytree(os.path.join(D.ROOT, 'fixtures', n), w, symlinks=True)
    if not os.path.exists(os.path.join(w, '.gitattributes')):
        shutil.copy(os.path.join(D.ROOT, '.gitattributes'), w)
    env = L.clean_env()
    R.git(w, 'init', '-q', '-b', 'fx/' + n)
    R.git(w, 'config', 'user.name', 'difftest'), R.git(w, 'config', 'user.email', 'difftest@example.invalid')
    R.git(w, 'add', '-A')
    c = D.cfg(n)
    for f in c.get('exec', []):
        R.git(w, 'update-index', '--chmod=+x', f)
    for link, target in c.get('symlinks', {}).items():
        b = subprocess.run(['git', '-C', w, 'hash-object', '-w', '--stdin'], input=target, check=True, capture_output=True, text=True).stdout.strip()
        R.git(w, 'update-index', '--add', '--cacheinfo', '120000,' + b + ',' + link)
    R.git(w, 'commit', '-qm', 'fixture ' + n)
    R.git(w, 'checkout', '-qf', '.')
    R.git(w, 'remote', 'add', 'origin', D.URL)
    open(os.path.join(w, '.git/info/exclude'), 'a').write('\n.lci.yml\n')
    return env


def tasks(w):
    import yaml
    out = []
    for f in glob.glob(os.path.join(w, '.github/workflows/*.y*ml')):
        try:
            js = (yaml.safe_load(open(f)) or {}).get('jobs') or {}
        except Exception:
            continue
        out += [{'job': os.path.basename(f) + '/' + str(j), 'inputs': ['**']} for j, v in js.items() if isinstance(v, dict) and 'uses' not in v]
    return out


def main(mode, a, b):
    import fcntl
    lock = open(os.path.join(R.W, 'sweep.lock'), 'w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)  # one sweep at a time: two in one folder gave false results
    w = os.path.join(R.W, 'sweep')
    n = bad = 0
    for fx in fixtures()[a:b]:
        n += 1
        print('#', a + n - 1, fx, file=sys.stderr, flush=True)
        gh = json.load(open(os.path.join(D.out_dir(fx), 'gh.json')))
        try:
            env = make(fx, w)
            cfg = {'parallel': 3, 'reuse': ['npm-ci', 'duplicate-legs'] + (['npm-ci-snapshot'] if mode == 'isolate' else []), 'task_cache': tasks(w)}
            if mode == 'isolate':
                cfg['isolate'] = True
            open(os.path.join(w, '.lci.yml'), 'w').write(json.dumps(cfg))
            d = [('run %d ' % k) + x for k in (1, 2) for x in R.diffs(gh, step(w, env, k))]
            if d:
                env = make(fx, w)
                known = set(x.split(' lci=')[0] for x in R.diffs(gh, R.lci(w, ['--no-cache'] + (['--isolate'] if mode == 'isolate' else []), env)))
                d = [x for x in d if x[6:].split(' lci=')[0] not in known]
            if d:
                bad += 1
                print(fx, '|', ' | '.join(x[:260] for x in d[:4]), flush=True)
        except Exception as e:
            print(fx, 'SKIP', repr(e)[:200], flush=True)
    print('%s %d:%d fixtures %d, differ %d' % (mode, a, b, n, bad), flush=True)


def step(w, env, k):
    if k == 2:
        R.git(w, 'commit', '-q', '--allow-empty', '-m', 'empty')
    return R.lci(w, [], env)


if __name__ == '__main__':
    if sys.argv[1] == 'list':
        x = fixtures()
        print(len(x), ' '.join(x) if len(sys.argv) > 2 else '')
    else:
        main(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
