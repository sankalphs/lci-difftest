#!/usr/bin/env python3
"""Publish zc-* fixtures (custom branch names, history with tags) and run lci with a local setup.

Usage (from D:\\Coding\\lci-difftest): python harness/zc_pub.py all <fixture>...
    python harness/zc_pub.py publish|win|linux|gh|compare <fixture>...

fixtures/<name>/zc.json:
  {"src": "<fixture dir with the files>", "branch": "<branch, default fx/<name>>",
   "plan": "plain"|"hist", "setup": [...], "twice": bool}
  plain: one root commit on the branch.
  hist : c0 (annotated tag <name>-v1.2.0), c1 (lightweight tag <name>-light), c2 = head.
  "symlinks": {"link": "target"}, "exec": ["file"] as difftest.json, for both plans.
setup/twice: see harness/zc_local.py.
"""
import base64, json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as d  # noqa: E402
import u_pub as u  # noqa: E402


def zcfg(name):
    return json.load(open(os.path.join(d.ROOT, 'fixtures', name, 'zc.json'), encoding='utf-8'))


def special(tmp, c):
    for f in c.get('exec', []):
        u.g(tmp, 'update-index', '--chmod=+x', f)
    for link, target in c.get('symlinks', {}).items():
        blob = u.g(tmp, 'hash-object', '-w', '--stdin', inp=target)
        u.g(tmp, 'update-index', '--add', '--cacheinfo', '120000,' + blob + ',' + link)


def subst(tmp, name):
    wf = os.path.join(tmp, '.github', 'workflows')
    for f in os.listdir(wf) if os.path.isdir(wf) else []:
        p = os.path.join(wf, f)
        t = open(p, encoding='utf-8').read()
        if '@NAME@' in t:
            open(p, 'w', encoding='utf-8', newline='').write(t.replace('@NAME@', name))


def publish(name):
    if not os.path.exists(os.path.join(d.ROOT, 'fixtures', name, 'zc.json')):
        return u.publish(name)  # a plain or u-* fixture
    c = zcfg(name)
    b = c.get('branch') or 'fx/' + name
    src = c.get('src', name)
    tmp = u.new_repo(b)
    u.delete(tmp, b)
    info = {}
    u.write(tmp, 'fixture.txt', name + '\n')  # unique SHAs per fixture
    if c.get('plan') == 'hist':
        tags = [name + '-v1.2.0', name + '-light']
        u.delete(tmp, *['refs/tags/' + t for t in tags], 'refs/tags/' + name + '-head', name + '-other', name + '-same')
        u.copy_src(tmp, src, workflows=False)
        u.g(tmp, 'add', '-A')
        special(tmp, c)
        c0 = u.commit(tmp, 'feat: library', add=False)
        env = dict(os.environ, GIT_COMMITTER_NAME=u.P[0], GIT_COMMITTER_EMAIL=u.P[1], GIT_COMMITTER_DATE=u.P[2])
        u.g(tmp, 'tag', '-a', tags[0], '-m', 'release 1.2.0', env=env)
        u.copy_src(tmp, src)
        subst(tmp, name)
        u.g(tmp, 'add', '-A')
        special(tmp, c)  # add -A drops the symlinks that only the index has
        c1 = u.commit(tmp, 'ci: add workflows', add=False)
        u.g(tmp, 'tag', tags[1])
        u.write(tmp, 'CHANGES.txt', 'head\n')
        u.g(tmp, 'add', '-A')
        special(tmp, c)
        sha = u.commit(tmp, 'fix: head commit', add=False)
        # <name>-other (outside fx/**: no run) at c0, for ref: <other branch>
        u.push(tmp, f'{c0}:refs/heads/{name}-other', *[f'refs/tags/{t}:refs/tags/{t}' for t in tags])
        # <name>-same (outside fx/**) and tag <name>-head at the tested commit
        u.g(tmp, 'tag', name + '-head')
        u.push(tmp, f'{sha}:refs/heads/{name}-same', f'refs/tags/{name}-head:refs/tags/{name}-head')
        time.sleep(3)
        u.push(tmp, f'{sha}:refs/heads/{b}')
        info = {'c0': c0, 'c1': c1, 'c2': sha, 'tags': tags}
    else:
        u.copy_src(tmp, src)
        subst(tmp, name)
        u.g(tmp, 'add', '-A')
        special(tmp, c)
        sha = u.commit(tmp, 'fixture ' + name, add=False)
        u.push(tmp, f'{sha}:refs/heads/{b}')
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
    m = {'name': name, 'branch': b, 'sha': sha, 'pushed': time.time(), 'u': info}
    json.dump(m, open(os.path.join(d.out_dir(name), 'meta.json'), 'w', encoding='utf-8'), indent=1)
    print('published', name, ascii(b), sha[:10], json.dumps(info))


def zc_env(name):
    c = zcfg(name)
    j = json.dumps({'setup': c.get('setup', []), 'twice': c.get('twice', False)}, separators=(',', ':'))
    return base64.b64encode(j.encode()).decode()


def b64(s):
    return 'b64:' + base64.b64encode(s.encode('utf-8')).decode()


def win(name):
    if not os.path.exists(os.path.join(d.ROOT, 'fixtures', name, 'zc.json')):
        return u.win(name)  # a plain or u-* fixture
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows.json')
    env = dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'],
               ZC_CFG=zc_env(name), ZC_RUN1=os.path.join(d.out_dir(name), 'windows-run1.json'))
    subprocess.run([sys.executable, os.path.join(d.ROOT, 'harness', 'zc_local.py'), d.URL, b64(m['branch']), m['sha'], out]
                   + d.cfg(name).get('lci_args', []), check=True, env=env)
    print('win', name, 'done')


def linux(name):
    if not os.path.exists(os.path.join(d.ROOT, 'fixtures', name, 'zc.json')):
        return u.linux(name)  # a plain or u-* fixture
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux.json'))
    run1 = d.wsl_path(os.path.join(d.out_dir(name), 'linux-run1.json'))
    script = d.wsl_path(os.path.join(d.ROOT, 'harness', 'zc_local.py'))
    args = ' '.join("'" + a + "'" for a in d.cfg(name).get('lci_args', []))
    cmd = (f"export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export ZC_CFG='{zc_env(name)}'; "
           f"export ZC_RUN1='{run1}'; cd ~; "
           f"python3 '{script}' '{d.URL}' '{b64(m['branch'])}' '{m['sha']}' '{out}' {args}")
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
