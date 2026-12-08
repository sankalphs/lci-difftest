#!/usr/bin/env python3
"""WR pull request driver (prefix wr). Reuses harness/pr_k.py + pr_local.py (unchanged).

Fixture: fixtures/<name>/base/, head/, optional base2/, pr.json {"n": N, "title": ..., "draft": bool}.
Branches: base fx/wr-base-N, head fx/wr-head-N (new N for each republish).
Commands (from D:\\Coding\\lci-difftest):
  wr_pr.py all <fixture>...      publish, open PR, sync commit H2, wait merge, gh + local legs, compare
  wr_pr.py local <fixture>...    local legs only
  wr_pr.py compare <fixture>...
  wr_pr.py cleanup <fixture>...  close PR, delete both branches (gh api)
Legs: out/<name>--pr: windows `--pr n` (detached at merge), linux `--event-file` (API payload);
      out/<name>--iso: windows `--pr n --isolate` (on the head branch). All with --parallel 1.
"""
import json, os, shutil, subprocess, sys, tempfile, threading, time

PB = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
os.environ.update(PB)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as D  # noqa: E402
import pr_k as K  # noqa: E402  (patches D.api to event=pull_request and D.cfg to split '--')

REPO, URL, ROOT = D.REPO, D.URL, D.ROOT
EXTRA = ['--parallel', '1']


def pcfg(name):
    return json.load(open(os.path.join(ROOT, 'fixtures', name, 'pr.json')))


def publish(name):
    fx = os.path.join(ROOT, 'fixtures', name)
    c = pcfg(name)
    base_b, head_b = f'fx/wr-base-{c["n"]}', f'fx/wr-head-{c["n"]}'
    tmp = tempfile.mkdtemp(prefix='wrpr-')
    g = lambda *a: K.git(tmp, *a)
    g('init', '-q', '-b', base_b)
    g('config', 'core.autocrlf', 'false')
    K.overlay(os.path.join(fx, 'base'), tmp)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(ROOT, '.gitattributes'), tmp)
    g('add', '-A')
    g('commit', '-qm', 'base ' + name)
    g('push', '-q', URL, base_b)
    g('checkout', '-q', '-b', head_b)
    K.overlay(os.path.join(fx, 'head'), tmp)
    g('add', '-A')
    g('commit', '-qm', 'change ' + name)
    h1 = g('rev-parse', 'HEAD')
    g('push', '-q', URL, head_b)
    if os.path.isdir(os.path.join(fx, 'base2')):
        g('checkout', '-q', base_b)
        K.overlay(os.path.join(fx, 'base2'), tmp)
        g('add', '-A')
        g('commit', '-qm', 'base update ' + name)
        g('push', '-q', URL, base_b)
        g('checkout', '-q', head_b)
    base_sha = g('rev-parse', base_b)
    cmd = ['gh', 'pr', 'create', '-R', REPO, '--base', base_b, '--head', head_b,
           '--title', c.get('title', 'difftest ' + name), '--body', 'difftest fixture (wr)']
    if c.get('draft'):
        cmd.append('--draft')
    url = D.sh(cmd).strip().splitlines()[-1]
    n = int(url.rstrip('/').split('/')[-1])
    st = {'name': name, 'base': base_b, 'head': head_b, 'base_sha': base_sha, 'h1': h1, 'number': n,
          'url': url, 'tmp': tmp}
    json.dump(st, open(K.state_path(name), 'w'), indent=1)
    print('published', name, 'PR', n, url, flush=True)
    return st


def run_linux(st, mode, out, extra=()):
    script = D.wsl_path(os.path.join(ROOT, 'harness', 'pr_local.py'))
    args = ' '.join("'" + a + "'" for a in extra)
    pb = ' '.join(f'export {k}={v};' for k, v in PB.items())
    cmd = (f'export PATH={D.LINUX_PATH}; {pb} export DIFFTEST_WORK=$HOME/difftest-work-wr; cd ~; '
           f"python3 '{script}' '{URL}' '{st['head']}' '{st['h2']}' '{st['merge']}' '{st['number']}' "
           f"'{D.wsl_path(out)}' {mode} {args}")
    subprocess.run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def local(name):
    st = json.load(open(K.state_path(name)))
    pr_dir, iso_dir = D.out_dir(name + '--pr'), D.out_dir(name + '--iso')
    ev = os.path.join(pr_dir, 'event.json')
    legs = [(K.run_win, 'pr', os.path.join(pr_dir, 'windows.json'), EXTRA),
            (run_linux, 'ef', os.path.join(pr_dir, 'linux.json'), [D.wsl_path(ev)] + EXTRA),
            (K.run_win, 'iso', os.path.join(iso_dir, 'windows.json'), EXTRA)]
    only = os.environ.get('WR_LEGS')
    for fn, mode, out, extra in legs:
        if only and mode not in only.split(','):
            continue
        try:
            fn(st, mode, out, extra)
            print('local', name, mode, 'done', flush=True)
        except Exception as e:
            print('ERROR', name, mode, e, flush=True)


def compare(name):
    src = os.path.join(D.out_dir(name + '--pr'), 'gh.json')
    shutil.copy(src, os.path.join(D.out_dir(name + '--iso'), 'gh.json'))
    for v in ('--pr', '--iso'):
        D.compare(name + v)


def cleanup(name):
    st = json.load(open(K.state_path(name)))
    subprocess.run(['gh', 'pr', 'close', '-R', REPO, str(st['number'])], capture_output=True)
    for b in (st['head'], st['base']):
        p = subprocess.run(['gh', 'api', '-X', 'DELETE', f'repos/{REPO}/git/refs/heads/{b}'], capture_output=True, text=True)
        print('delete', b, p.returncode)
    print('cleaned', name)


def run_all(names):
    sts = [publish(n) for n in names]
    for st in sts:
        K.sync(st)
    for st in sts:
        K.wait_merge(st)
        os.makedirs(D.out_dir(st['name'] + '--iso'), exist_ok=True)
        shutil.copy(os.path.join(D.out_dir(st['name'] + '--pr'), 'meta.json'),
                    os.path.join(D.out_dir(st['name'] + '--iso'), 'meta.json'))
    errs = []

    def collect():
        for st in sts:
            try:
                D.gh(st['name'] + '--pr')
            except Exception as e:
                errs.append(e)
                print('ERROR gh', st['name'], e, flush=True)
    t = threading.Thread(target=collect)
    t.start()
    for n in names:
        local(n)
    t.join()
    for n in names:
        try:
            compare(n)
        except Exception as e:
            print('ERROR compare', n, e, flush=True)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'local': local, 'compare': compare, 'cleanup': cleanup}[cmd](n)
