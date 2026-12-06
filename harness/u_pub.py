#!/usr/bin/env python3
"""Publish u-* fixtures with several commits, tags or submodules, then run them as difftest.py.

Usage (from D:\\Coding\\lci-difftest): python harness/u_pub.py all <fixture>...
    (publish, win+linux, gh, compare; one `all` at a time, as difftest.py)
    python harness/u_pub.py publish|win|linux|gh|compare <fixture>...

fixtures/<name>/u.json: {"plan": "new"|"ff"|"force"|"git"|"sub", "src": "<fixture dir with the files>"}
  new   : new branch fx/<name> with 3 commits + a merge of fx/<name>-side (base fx/<name>-base on the remote)
  ff    : fx/<name> first pushed at commit 1, then fast-forwarded to the merge; lci sees origin/fx/<name> = commit 1
  force : fx/<name> first pushed at an unrelated commit X (kept on fx/<name>-old), then forced to the merge
  git   : 3 commits, annotated tag <name>-v1.2.0 on the root, lightweight tag <name>-light on commit 2
  sub   : submodule vendor/lib (branch fx/<name>-lib) with a nested submodule leaf (fx/<name>-leaf),
          both with the relative URL ../lci-difftest.git
Workflows must use `on: push: branches: ['fx/**']` (tag pushes must not start runs).
"""
import json, os, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as d  # noqa: E402

URL = d.URL
A = ('Ünïcödé Äuthor', 'author.u@example.invalid', '2026-01-02T03:04:05+05:30')
C = ('Cömmitter Name', 'committer.u@example.invalid', '2026-02-03T04:05:06-08:00')
P = ('difftest', 'difftest@example.invalid', '2026-03-04T05:06:07+00:00')


def ucfg(name):
    return json.load(open(os.path.join(d.ROOT, 'fixtures', name, 'u.json'), encoding='utf-8'))


def g(tmp, *a, env=None, inp=None):
    return subprocess.run(['git', '-C', tmp] + list(a), check=True, capture_output=True, text=True,
                          encoding='utf-8', input=inp, env=env).stdout.strip()


def new_repo(branch):
    tmp = tempfile.mkdtemp(prefix='ufx-')
    g(tmp, 'init', '-q', '-b', branch)
    g(tmp, 'config', 'core.autocrlf', 'false')
    shutil.copy(os.path.join(d.ROOT, '.gitattributes'), tmp)
    return tmp


def write(tmp, rel, text):
    p = os.path.join(tmp, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def commit(tmp, msg, author=P, committer=P, verbatim=False, merge=None, add=True):
    env = dict(os.environ, GIT_AUTHOR_NAME=author[0], GIT_AUTHOR_EMAIL=author[1], GIT_AUTHOR_DATE=author[2],
               GIT_COMMITTER_NAME=committer[0], GIT_COMMITTER_EMAIL=committer[1], GIT_COMMITTER_DATE=committer[2])
    mf = os.path.join(tempfile.mkdtemp(prefix='umsg-'), 'msg')
    with open(mf, 'wb') as f:
        f.write(msg.encode('utf-8'))
    if add:
        g(tmp, 'add', '-A')
    if merge:
        g(tmp, 'merge', '-q', '--no-ff', '--no-edit', merge, env=env)
        g(tmp, 'commit', '-q', '--amend', '-F', mf, env=env)
    else:
        g(tmp, 'commit', '-q', '-F', mf, *(['--cleanup=verbatim'] if verbatim else []), env=env)
    return g(tmp, 'rev-parse', 'HEAD')


def push(tmp, *specs):
    for attempt in range(3):
        try:
            g(tmp, '-c', 'http.postBuffer=1048576', 'push', '-q', '--force', URL, *specs)
            return
        except subprocess.CalledProcessError as e:
            if attempt == 2:
                raise RuntimeError(e.stderr)
            time.sleep(10)


def delete(tmp, *refs):
    for r in refs:  # one by one: a missing ref fails the whole push
        subprocess.run(['git', '-C', tmp, 'push', '-q', URL, '--delete', r], capture_output=True)


def copy_src(tmp, src, workflows=True):
    s = os.path.join(d.ROOT, 'fixtures', src)
    for root, dirs, files in os.walk(s):
        rel = os.path.relpath(root, s)
        if not workflows and rel.replace('\\', '/').startswith('.github'):
            continue
        for f in files:
            if f in ('u.json', 'difftest.json'):
                continue
            dst = os.path.join(tmp, rel, f)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy(os.path.join(root, f), dst)


def gitlink(tmp, path, sha):
    g(tmp, 'update-index', '--add', '--cacheinfo', '160000,' + sha + ',' + path)


def plan_payload(name, src, plan):
    b = 'fx/' + name
    tmp = new_repo(b)
    delete(tmp, b, b + '-old')
    for f in ('keep', 'del', 'mod'):
        write(tmp, f'data/{f}.txt', f + '\n')
    write(tmp, 'data/fixture.txt', name + '\n')  # unique SHAs per fixture
    c0 = commit(tmp, 'base: data files')
    g(tmp, 'checkout', '-q', '-b', 'side')
    write(tmp, 'data/side.txt', 'side\n')
    s = commit(tmp, 'side: add side.txt')
    g(tmp, 'checkout', '-q', b)
    push(tmp, f'{c0}:refs/heads/{b}-base', f'{s}:refs/heads/{b}-side')
    copy_src(tmp, src)
    write(tmp, 'data/new.txt', 'new\n')
    c1 = commit(tmp, 'feat: ünïcode ✓ subject — 日本語\n\nbody line 1\n  indented line 2\n\n\n', A, C)
    os.remove(os.path.join(tmp, 'data', 'del.txt'))
    write(tmp, 'data/mod.txt', 'mod changed\n')
    write(tmp, 'data/sub/deep.txt', 'deep\n')
    c2 = commit(tmp, '\n  WIP: leading blank, trailing spaces   \r\nCRLF line\r\n\ttab line\n\n\n', P, C, verbatim=True)
    c3 = commit(tmp, 'Merge side branch ✓\n\nmerge body\n', C, C, merge='side')
    before = None
    if plan == 'ff':
        push(tmp, f'{c1}:refs/heads/{b}')
        before = c1
    elif plan == 'force':
        g(tmp, 'checkout', '-q', '-b', 'old', c0)
        copy_src(tmp, src)
        write(tmp, 'data/x.txt', 'x\n')
        x = commit(tmp, 'old: unrelated tip X')
        push(tmp, f'{x}:refs/heads/{b}-old', f'{x}:refs/heads/{b}')
        g(tmp, 'checkout', '-q', b)
        before = x
    time.sleep(5 if before else 0)
    push(tmp, f'{c3}:refs/heads/{b}')
    return tmp, c3, {'c0': c0, 'side': s, 'c1': c1, 'c2': c2, 'c3': c3, 'before': before}


def plan_git(name, src):
    b = 'fx/' + name
    tmp = new_repo(b)
    tags = [f'{name}-v1.2.0', f'{name}-light']
    delete(tmp, b, *['refs/tags/' + t for t in tags])
    copy_src(tmp, src, workflows=False)
    write(tmp, 'fixture.txt', name + '\n')  # unique SHAs per fixture
    c0 = commit(tmp, 'feat: library')
    env = dict(os.environ, GIT_COMMITTER_NAME=P[0], GIT_COMMITTER_EMAIL=P[1], GIT_COMMITTER_DATE=P[2])
    g(tmp, 'tag', '-a', tags[0], '-m', 'release 1.2.0', env=env)
    copy_src(tmp, src)
    c1 = commit(tmp, 'ci: add workflows')
    g(tmp, 'tag', tags[1])
    write(tmp, 'CHANGES.txt', 'head\n')
    c2 = commit(tmp, 'fix: head commit')
    push(tmp, f'{c2}:refs/heads/{b}', *[f'refs/tags/{t}:refs/tags/{t}' for t in tags])
    return tmp, c2, {'c0': c0, 'c1': c1, 'c2': c2, 'tags': tags}


def plan_sub(name, src):
    b = 'fx/' + name
    leaf = new_repo(b + '-leaf')
    write(leaf, 'leaf.txt', 'leaf-data-42\n')
    lsha = commit(leaf, 'leaf')
    push(leaf, f'{lsha}:refs/heads/{b}-leaf')
    lib = new_repo(b + '-lib')
    write(lib, 'VERSION', '3.1.4\n')
    write(lib, 'calc.py', 'VERSION = "3.1.4"\n\n\ndef add(a, b):\n    return a + b\n\n\n'
                          'def div(a, b):\n    return a // b  # bug: floor division\n')
    write(lib, '.gitmodules', '[submodule "leaf"]\n\tpath = leaf\n\turl = ../lci-difftest.git\n')
    g(lib, 'add', '-A')
    gitlink(lib, 'leaf', lsha)  # after add -A: add -A drops a gitlink without a directory
    libsha = commit(lib, 'lib', add=False)
    push(lib, f'{libsha}:refs/heads/{b}-lib')
    tmp = new_repo(b)
    delete(tmp, b)
    copy_src(tmp, src)
    write(tmp, '.gitmodules', '[submodule "vendor/lib"]\n\tpath = vendor/lib\n\turl = ../lci-difftest.git\n')
    write(tmp, 'fixture.txt', name + '\n')  # unique SHAs per fixture
    g(tmp, 'add', '-A')
    gitlink(tmp, 'vendor/lib', libsha)  # after add -A: add -A drops a gitlink without a directory
    sha = commit(tmp, 'super with submodule', add=False)
    push(tmp, f'{sha}:refs/heads/{b}')
    for t in (leaf, lib):
        shutil.rmtree(t, ignore_errors=True)
    return tmp, sha, {'lib': libsha, 'leaf': lsha}


def plan_ts(name, src):
    b = 'fx/' + name
    tmp = new_repo(b)
    delete(tmp, b)
    copy_src(tmp, src)
    write(tmp, 'fixture.txt', name + '\n')
    # author date +05:30, committer date in UTC (+00:00)
    sha = commit(tmp, 'ts: author and committer dates differ', A, ('Cömmitter Name', 'committer.u@example.invalid', '2026-02-03T04:05:06+00:00'))
    push(tmp, f'{sha}:refs/heads/{b}')
    return tmp, sha, {}


def publish(name):
    if not os.path.exists(os.path.join(d.ROOT, 'fixtures', name, 'u.json')):
        d.publish(name)  # a plain fixture: one root commit, as difftest.py
        return
    c = ucfg(name)
    src = c.get('src', name)
    plan = c['plan']
    if plan in ('new', 'ff', 'force'):
        tmp, sha, info = plan_payload(name, src, plan)
    elif plan == 'ts':
        tmp, sha, info = plan_ts(name, src)
    elif plan == 'git':
        tmp, sha, info = plan_git(name, src)
    else:
        tmp, sha, info = plan_sub(name, src)
    shutil.rmtree(tmp, ignore_errors=True)
    m = {'name': name, 'branch': 'fx/' + name, 'sha': sha, 'pushed': time.time(), 'u': info}
    json.dump(m, open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, sha[:10], json.dumps(info))


def before_of(name):
    return (d.meta(name).get('u') or {}).get('before') or ''


def win(name):
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows.json')
    env = dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'], U_BEFORE=before_of(name))
    subprocess.run([sys.executable, os.path.join(d.ROOT, 'harness', 'u_local.py'), URL, m['branch'], m['sha'], out]
                   + d.cfg(name).get('lci_args', []), check=True, env=env)
    print('win', name, 'done')


def linux(name):
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux.json'))
    script = d.wsl_path(os.path.join(d.ROOT, 'harness', 'u_local.py'))
    args = ' '.join("'" + a + "'" for a in d.cfg(name).get('lci_args', []))
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export U_BEFORE={before_of(name)}; cd ~; '
           f"python3 '{script}' '{URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)
    print('linux', name, 'done')


def run_all(names):
    import concurrent.futures as cf
    for n in names:
        publish(n)
    with cf.ThreadPoolExecutor(4) as ex:
        futs = [ex.submit(f, n) for n in names for f in (win, linux, d.gh)]
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e)
    for n in names:
        d.compare(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'publish': publish, 'gh': d.gh, 'win': win, 'linux': linux, 'compare': d.compare}[cmd](n)
