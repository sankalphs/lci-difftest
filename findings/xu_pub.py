#!/usr/bin/env python3
"""XU publisher: difftest.py with extra tree entries and real LFS objects.

Usage (from D:\\Coding\\lci-difftest): python findings/xu_pub.py all|publish|win|linux|gh|compare <fixture>...
fixtures/<name>/xu.json (optional):
  "extra": {"path": "text"}   blob added with update-index --cacheinfo (names NTFS cannot hold, case twins)
  "lfs":   {"path": "text"}   file tracked by git-lfs (attribute appended to .gitattributes), objects
                              uploaded with git lfs push before the branch push
  "gitlinks": {"path": "sha"} submodule entry (mode 160000); .gitmodules comes from the fixture
  "gh_timeout": seconds      wait for GitHub runs (default 3600; use a small value when GitHub starts none)
difftest.json keys (exec, symlinks, lci_args, ignore_markers) work as in difftest.py.
"""
import json, os, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as d  # noqa: E402


def xcfg(name):
    p = os.path.join(d.ROOT, 'fixtures', name, 'xu.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def publish(name):
    src = os.path.join(d.ROOT, 'fixtures', name)
    tmp = tempfile.mkdtemp(prefix='xufx-')
    shutil.copytree(src, tmp, dirs_exist_ok=True)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(d.ROOT, '.gitattributes'), tmp)
    x = xcfg(name)
    g = ['git', '-c', 'core.protectNTFS=false', '-C', tmp]
    d.sh(g + ['init', '-q', '-b', 'fx/' + name])
    d.sh(g + ['config', 'core.autocrlf', 'false'])
    lfs = x.get('lfs', {})
    if lfs:
        with open(os.path.join(tmp, '.gitattributes'), 'a', encoding='utf-8', newline='\n') as f:
            for p in lfs:
                f.write(p + ' filter=lfs diff=lfs merge=lfs -text\n')
        for p, text in lfs.items():
            fp = os.path.join(tmp, p)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            with open(fp, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
    d.sh(g + ['add', '-A'])
    for p in lfs:
        blob = d.sh(g + ['cat-file', '-p', ':' + p])
        assert blob.startswith('version https://git-lfs'), 'not an LFS pointer: ' + p
    c = d.cfg(name)
    for f in c.get('exec', []):
        d.sh(g + ['update-index', '--chmod=+x', f])
    for link, target in c.get('symlinks', {}).items():
        blob = subprocess.run(g + ['hash-object', '-w', '--stdin'], input=target, check=True,
                              capture_output=True, text=True).stdout.strip()
        d.sh(g + ['update-index', '--add', '--cacheinfo', '120000,' + blob + ',' + link])
    for p, text in x.get('extra', {}).items():
        blob = subprocess.run(g + ['hash-object', '-w', '--no-filters', '--stdin'], input=text.encode('utf-8'),
                              check=True, capture_output=True).stdout.decode().strip()
        d.sh(g + ['update-index', '--add', '--cacheinfo', '100644,' + blob + ',' + p])
    for p, sha in x.get('gitlinks', {}).items():
        d.sh(g + ['update-index', '--add', '--cacheinfo', '160000,' + sha + ',' + p])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    subprocess.run(g + ['commit', '-qm', 'fixture ' + name], check=True, env=env)
    sha = d.sh(g + ['rev-parse', 'HEAD']).strip()
    if lfs:
        d.sh(g + ['lfs', 'push', d.URL, 'fx/' + name])
    for attempt in range(3):
        try:
            d.sh(['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q', '--force', '--no-verify',
                  d.URL, 'fx/' + name])
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(10)
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump({'name': name, 'branch': 'fx/' + name, 'sha': sha, 'pushed': time.time()},
              open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, sha[:10])


def gh(name):
    d.gh(name, timeout=xcfg(name).get('gh_timeout', 3600))


def run_all(names, pub=True):
    for n in names:
        if pub:
            publish(n)
    with cf.ThreadPoolExecutor(4) as ex:
        futs = [ex.submit(f, n) for n in names for f in (d.win, d.linux, gh)]
        for f in futs:
            try:
                f.result()
            except Exception as e:
                print('ERROR', e)
    for n in names:
        try:
            d.compare(n)
        except Exception as e:
            print('ERROR compare', n, e)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    elif cmd == 'rest':  # after publish: win+linux+gh, compare
        run_all(names, pub=False)
    else:
        for n in names:
            {'publish': publish, 'gh': gh, 'win': d.win, 'linux': d.linux, 'compare': d.compare}[cmd](n)
