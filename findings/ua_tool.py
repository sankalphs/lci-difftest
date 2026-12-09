"""UA helper: publish a fixture as one or more commits (one push each, so GitHub runs each commit), run
lci WITHOUT --no-cache in one persistent clone per host (findings/ua_local.py), fetch GitHub, compare.

usage (from D:\\Coding\\lci-difftest):
  python findings/ua_tool.py all <fx>...      publish, win+linux, gh, compare
  python findings/ua_tool.py pub|win|linux|gh|compare <fx>...
  python findings/ua_tool.py clean            delete the ua clones and private tool caches (both hosts)

fixtures/<fx>/ua.json (optional):
  {"commits": ["c1", "c2"],        overlay dirs; commit k = commit k-1 + files of <ck>; <ck>/.ua-delete lists paths to remove
   "lci_args": [...],               extra lci args for every run (default ["--parallel", "1"])
   "private_tool_cache": true,      LCI_TOOL_CACHE = %TEMP%/ua-tc (Windows), ~/ua-tc (WSL), wiped before the first run
   "extra": [{"after": k, "label": "nc", "args": ["--no-cache"], "env": {"X": "1"}}]}   extra runs at commit k
Without "commits" the whole fixture dir (minus ua.json) is one commit.
Out dirs: out/<fx>.<k> (and out/<fx>.<k><label> for extra runs); report.md as difftest.py.
"""
import concurrent.futures as cf
import json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as dt  # noqa: E402

LOCAL = os.path.join(ROOT, 'findings', 'ua_local.py')


def ucfg(fx):
    p = os.path.join(ROOT, 'fixtures', fx, 'ua.json')
    return json.load(open(p)) if os.path.exists(p) else {}


def plan(fx):
    """[(outname, commit index k, extra-run dict or None)] in run order."""
    c = ucfg(fx)
    n = len(c.get('commits') or ['.'])
    out = []
    for k in range(1, n + 1):
        out.append((f'{fx}.{k}', k, None))
        for e in c.get('extra', []):
            if e['after'] == k:
                out.append((f'{fx}.{k}{e["label"]}', k, e))
    return out


def git(tmp, *a, **kw):
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    return subprocess.run(['git', '-C', tmp] + list(a), check=True, capture_output=True, text=True, env=env, **kw).stdout


def pub(fx):
    src = os.path.join(ROOT, 'fixtures', fx)
    c = ucfg(fx)
    tmp = tempfile.mkdtemp(prefix='ua-pub-')
    git(tmp, 'init', '-q', '-b', 'fx/' + fx)
    git(tmp, 'config', 'core.autocrlf', 'false')
    commits = c.get('commits')
    shas = []
    for k, cd in enumerate(commits or [None], 1):
        if cd is None:
            shutil.copytree(src, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('ua.json', '.git'))
        else:
            shutil.copytree(os.path.join(src, cd), tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.ua-delete'))
            dl = os.path.join(src, cd, '.ua-delete')
            if os.path.exists(dl):
                for line in open(dl).read().split():
                    p = os.path.join(tmp, line)
                    if os.path.isdir(p):
                        shutil.rmtree(p)
                    elif os.path.exists(p):
                        os.remove(p)
        if not os.path.exists(os.path.join(tmp, '.gitattributes')):
            shutil.copy(os.path.join(ROOT, '.gitattributes'), tmp)
        git(tmp, 'add', '-A')
        git(tmp, 'commit', '-q', '--allow-empty', '-m', f'fixture {fx} commit {k}')
        sha = git(tmp, 'rev-parse', 'HEAD').strip()
        for attempt in range(3):
            try:
                git(tmp, '-c', 'http.postBuffer=1048576', 'push', '-q', '--force', dt.URL, 'fx/' + fx)
                break
            except subprocess.CalledProcessError:
                if attempt == 2:
                    raise
                time.sleep(10)
        shas.append(sha)
        print('pushed', fx, k, sha[:10], flush=True)
        if k < len(commits or [None]):
            time.sleep(5)
    dt.rmtree_rw(tmp)
    for name, k, _e in plan(fx):
        json.dump({'name': name, 'branch': 'fx/' + fx, 'sha': shas[k - 1], 'pushed': time.time()},
                  open(os.path.join(dt.out_dir(name), 'meta.json'), 'w'), indent=1)


def spec(fx, side):
    c = ucfg(fx)
    runs = []
    for name, k, e in plan(fx):
        m = dt.meta(name)
        out = os.path.join(dt.out_dir(name), side + '.json')
        runs.append({'sha': m['sha'], 'out': dt.wsl_path(out) if side == 'linux' else out,
                     'env': (e or {}).get('env') or {}, 'args': (e or {}).get('args') or []})
    s = {'url': dt.URL, 'branch': 'fx/' + fx, 'runs': runs,
         'lci_args': c.get('lci_args', ['--parallel', '1']), 'wipe_tool_cache': True}
    if side == 'windows':
        s['work'] = os.path.join(tempfile.gettempdir(), 'ua-work', fx)
        if c.get('private_tool_cache'):
            s['tool_cache'] = os.path.join(tempfile.gettempdir(), 'ua-tc')
    else:
        s['work'] = '~/ua-work/' + fx
        if c.get('private_tool_cache'):
            s['tool_cache'] = '~/ua-tc'
    p = os.path.join(dt.out_dir(fx + '.1'), 'ua-spec-' + side + '.json')
    json.dump(s, open(p, 'w', encoding='utf-8'), indent=1)
    return p


def win(fx):
    p = spec(fx, 'windows')
    subprocess.run([sys.executable, LOCAL, p], check=True,
                   env=dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH']))
    print('win', fx, 'done', flush=True)


def linux(fx):
    p = dt.wsl_path(spec(fx, 'linux'))
    cmd = (f'export PATH={dt.LINUX_PATH}; cd ~; '
           f"python3 '{dt.wsl_path(LOCAL)}' '{p}'")
    subprocess.run(['wsl', '-d', dt.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', fx, 'done', flush=True)


def gh(fx):
    done = {}
    for name, k, _e in plan(fx):
        base = f'{fx}.{k}'
        if base not in done:
            dt.gh(base)
            done[base] = True
        if name != base:
            shutil.copy(os.path.join(dt.out_dir(base), 'gh.json'), os.path.join(dt.out_dir(name), 'gh.json'))


def compare(fx):
    for name, _k, _e in plan(fx):
        dt.compare(name)
        for side in ('windows', 'linux'):
            p = os.path.join(dt.out_dir(name), side + '.json')
            if os.path.exists(p):
                r = json.load(open(p, encoding='utf-8'))
                s = r.get('summary') or {}
                print(f'  [{side}] ok={r.get("ok")} legs_reused={s.get("legs_reused")} legs_cached={s.get("legs_cached")} '
                      f'parity={json.dumps(r.get("parity"))[:200]}')
                for w in r.get('warnings') or []:
                    if 'task cache' in str(w) or 'reuse' in str(w).lower():
                        print('   warn:', str(w)[:300])
                for jk, j in sorted(r['jobs'].items()):
                    if j.get('reason'):
                        print(f'   {jk}: {j["conclusion"]} {j["reason"]} {(j.get("error") or "")[:160]}')


def clean():
    for p in (os.path.join(tempfile.gettempdir(), 'ua-work'), os.path.join(tempfile.gettempdir(), 'ua-tc')):
        if os.path.exists(p):
            dt.rmtree_rw(p)
    subprocess.run(['wsl', '-d', dt.DISTRO, '-e', 'bash', '-c', 'rm -rf ~/ua-work ~/ua-tc'],
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('cleaned')


def run_all(fxs):
    for fx in fxs:
        pub(fx)
    with cf.ThreadPoolExecutor(3) as ex:
        futs = []
        # one side at a time per host: windows fixtures in sequence, linux fixtures in sequence
        futs.append(ex.submit(lambda: [win(fx) for fx in fxs]))
        futs.append(ex.submit(lambda: [linux(fx) for fx in fxs]))
        futs.append(ex.submit(lambda: [gh(fx) for fx in fxs]))
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e, flush=True)
    for fx in fxs:
        compare(fx)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    elif cmd == 'clean':
        clean()
    else:
        for n in names:
            {'pub': pub, 'win': win, 'linux': linux, 'gh': gh, 'compare': compare}[cmd](n)
