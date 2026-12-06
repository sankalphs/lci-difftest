#!/usr/bin/env python3
"""Pull request difftest (prefix k): real GitHub pull_request runs against lci PR replay.

Fixture: fixtures/<name>/base/ (base branch files), head/ (overlay for the head commit),
optional base2/ (overlay committed to base AFTER head forks), optional pr.json {"draft": bool},
optional difftest.json (ignore_markers).

Commands (from D:\\Coding\\lci-difftest, Windows):
  pr_k.py all <fixture>...     publish base+head, open PR, push a sync commit, run lci, compare
  pr_k.py local <fixture>...   rerun only the lci legs and compare (PR must be open)
  pr_k.py compare <fixture>...
  pr_k.py cleanup <fixture>... close the PRs, delete both branches
Flow: base B0 -> head H1 (=B0+head/) -> [base B1 = B0+base2/] -> PR opened -> head H2 (empty commit)
  -> compare against the GitHub runs with event=pull_request, head_sha=H2 (action synchronize).
Outputs: out/<name>--pr (windows: --pr <n>, linux: --event-file), out/<name>--plain (--event pull_request).
"""
import json, os, shutil, subprocess, sys, tempfile, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as D  # noqa: E402

REPO, URL, ROOT = D.REPO, D.URL, D.ROOT
GENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
            GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')

_orig_api, _orig_cfg = D.api, D.cfg


def _api(path):
    if '/actions/runs?head_sha=' in path:
        path += '&event=pull_request'
    return _orig_api(path)


D.api = _api
D.cfg = lambda name: _orig_cfg(name.split('--')[0])


def git(tmp, *a):
    if a[0] == 'push':  # pushes fail now and then (network); retry
        for i in range(4):
            p = subprocess.run(['git', '-C', tmp] + list(a), capture_output=True, text=True, env=GENV)
            if p.returncode == 0:
                return ''
            print('push retry', a[-1], p.stderr.strip()[-200:])
            time.sleep(10 * (i + 1))
    return subprocess.run(['git', '-C', tmp] + list(a), check=True, capture_output=True, text=True, env=GENV).stdout.strip()


def overlay(src, dst):
    # An overlay may hold .delete (one path per line) and .rename ("old new" per line).
    # shutil.copy (not copy2): a fresh mtime, so git's stat cache sees same-size changes.
    shutil.copytree(src, dst, dirs_exist_ok=True, copy_function=shutil.copy)
    for f in ('.delete', '.rename'):
        p = os.path.join(dst, f)
        if not os.path.exists(p):
            continue
        for line in open(p).read().split('\n'):
            parts = line.split()
            if f == '.delete' and parts:
                os.remove(os.path.join(dst, parts[0]))
            elif f == '.rename' and len(parts) == 2:
                os.makedirs(os.path.dirname(os.path.join(dst, parts[1])) or dst, exist_ok=True)
                os.replace(os.path.join(dst, parts[0]), os.path.join(dst, parts[1]))
        os.remove(p)


def state_path(name):
    return os.path.join(D.out_dir(name), 'pr_state.json')


def publish(name):
    fx = os.path.join(ROOT, 'fixtures', name)
    pcfg = json.load(open(os.path.join(fx, 'pr.json'))) if os.path.exists(os.path.join(fx, 'pr.json')) else {}
    base_b, head_b = 'fx/' + name + '-base', 'fx/' + name
    for num in json.loads(D.sh(['gh', 'pr', 'list', '-R', REPO, '--head', head_b, '--state', 'open', '--json', 'number'])):
        D.sh(['gh', 'pr', 'close', '-R', REPO, str(num['number'])])
    tmp = tempfile.mkdtemp(prefix='fxpr-')
    git(tmp, 'init', '-q', '-b', base_b)
    git(tmp, 'config', 'core.autocrlf', 'false')
    overlay(os.path.join(fx, 'base'), tmp)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(ROOT, '.gitattributes'), tmp)
    git(tmp, 'add', '-A')
    git(tmp, 'commit', '-qm', 'base ' + name)
    git(tmp, 'push', '-q', '--force', URL, base_b)
    git(tmp, 'checkout', '-q', '-b', head_b)
    overlay(os.path.join(fx, 'head'), tmp)
    git(tmp, 'add', '-A')
    git(tmp, 'commit', '-qm', 'change ' + name)
    h1 = git(tmp, 'rev-parse', 'HEAD')
    git(tmp, 'push', '-q', '--force', URL, head_b)
    if os.path.isdir(os.path.join(fx, 'base2')):
        git(tmp, 'checkout', '-q', base_b)
        overlay(os.path.join(fx, 'base2'), tmp)
        git(tmp, 'add', '-A')
        git(tmp, 'commit', '-qm', 'base update ' + name)
        git(tmp, 'push', '-q', URL, base_b)
        git(tmp, 'checkout', '-q', head_b)
    base_sha = git(tmp, 'rev-parse', base_b)
    cmd = ['gh', 'pr', 'create', '-R', REPO, '--base', base_b, '--head', head_b,
           '--title', 'difftest ' + name, '--body', 'difftest fixture']
    if pcfg.get('draft'):
        cmd.append('--draft')
    url = D.sh(cmd).strip().splitlines()[-1]
    n = int(url.rstrip('/').split('/')[-1])
    st = {'name': name, 'base': base_b, 'head': head_b, 'base_sha': base_sha, 'h1': h1, 'number': n,
          'url': url, 'tmp': tmp}
    json.dump(st, open(state_path(name), 'w'), indent=1)
    print('published', name, 'PR', n, url)
    return st


def sync(st):
    # Wait for the opened runs to exist, then push an empty commit (synchronize).
    t0 = time.time()
    while time.time() - t0 < 180:
        runs = _api(f'repos/{REPO}/actions/runs?head_sha={st["h1"]}')['workflow_runs']
        if runs:
            break
        time.sleep(10)
    tmp = st['tmp']
    git(tmp, 'commit', '-q', '--allow-empty', '-m', 'sync ' + st['name'])
    st['h2'] = git(tmp, 'rev-parse', 'HEAD')
    git(tmp, 'push', '-q', URL, st['head'])
    st['pushed'] = time.time()
    shutil.rmtree(tmp, ignore_errors=True)
    print('synced', st['name'], st['h2'][:10])


def wait_merge(st):
    t0 = time.time()
    while time.time() - t0 < 600:
        pr = _api(f'repos/{REPO}/pulls/{st["number"]}')
        m = pr.get('merge_commit_sha')
        if m and pr.get('mergeable') is not None and pr['head']['sha'] == st['h2']:
            parents = [p['sha'] for p in _api(f'repos/{REPO}/commits/{m}')['parents']]
            if parents == [st['base_sha'], st['h2']]:
                st['merge'] = m
                st['pr'] = pr
                break
        time.sleep(10)
    else:
        raise RuntimeError('no merge commit for ' + st['name'])
    name = st['name']
    for v in ('--pr', '--plain'):
        json.dump({'name': name + v, 'branch': st['head'], 'sha': st['h2'], 'pushed': st['pushed']},
                  open(os.path.join(D.out_dir(name + v), 'meta.json'), 'w'), indent=1)
    pr = st.pop('pr')
    ev = {'action': 'synchronize', 'number': st['number'], 'before': st['h1'], 'after': st['h2'],
          'pull_request': pr, 'repository': pr['base']['repo']}
    json.dump(ev, open(os.path.join(D.out_dir(name + '--pr'), 'event.json'), 'w'), indent=1)
    json.dump(st, open(state_path(name), 'w'), indent=1)
    print('merge', name, st['merge'][:10])


def run_win(st, mode, out, extra=()):
    subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'pr_local.py'), URL, st['head'], st['h2'],
                    st['merge'], str(st['number']), out, mode] + list(extra), check=True,
                   env=dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH']))


def run_linux(st, mode, out, extra=()):
    script = D.wsl_path(os.path.join(ROOT, 'harness', 'pr_local.py'))
    args = ' '.join("'" + a + "'" for a in extra)
    cmd = (f'export PATH={D.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; cd ~; '
           f"python3 '{script}' '{URL}' '{st['head']}' '{st['h2']}' '{st['merge']}' '{st['number']}' "
           f"'{D.wsl_path(out)}' {mode} {args}")
    subprocess.run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def local(name):
    st = json.load(open(state_path(name)))
    pr_dir, plain_dir = D.out_dir(name + '--pr'), D.out_dir(name + '--plain')
    ev = os.path.join(pr_dir, 'event.json')
    legs = [(run_win, 'pr', os.path.join(pr_dir, 'windows.json'), ()),
            (run_linux, 'ef', os.path.join(pr_dir, 'linux.json'), (D.wsl_path(ev),)),
            (run_win, 'plain', os.path.join(plain_dir, 'windows.json'), ()),
            (run_linux, 'plain', os.path.join(plain_dir, 'linux.json'), ())]
    for fn, mode, out, extra in legs:
        try:
            fn(st, mode, out, extra)
            print('local', name, fn.__name__, mode, 'done')
        except Exception as e:
            print('ERROR', name, fn.__name__, mode, e)


def compare(name):
    src = os.path.join(D.out_dir(name + '--pr'), 'gh.json')
    shutil.copy(src, os.path.join(D.out_dir(name + '--plain'), 'gh.json'))
    for v in ('--pr', '--plain'):
        D.compare(name + v)


def cleanup(name):
    st = json.load(open(state_path(name)))
    subprocess.run(['gh', 'pr', 'close', '-R', REPO, str(st['number'])], capture_output=True)
    for b in (st['head'], st['base']):
        subprocess.run(['git', 'push', '-q', URL, '--delete', b], capture_output=True)
    print('cleaned', name)


def run_all(names):
    sts = [publish(n) for n in names]
    for st in sts:
        sync(st)
    for st in sts:
        wait_merge(st)
    errs = []

    def collect():
        for st in sts:
            try:
                D.gh(st['name'] + '--pr')
            except Exception as e:
                errs.append(e)
                print('ERROR gh', st['name'], e)
    t = threading.Thread(target=collect)
    t.start()
    for n in names:
        local(n)
    t.join()
    for n in names:
        try:
            compare(n)
        except Exception as e:
            print('ERROR compare', n, e)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'local': local, 'compare': compare, 'cleanup': cleanup}[cmd](n)
