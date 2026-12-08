#!/usr/bin/env python3
"""WU publisher: difftest.py with raw (unfiltered) blobs, for line-ending and path fixtures.

Usage (from D:\\Coding\\lci-difftest): python findings/wu_pub.py all|rest|publish|win|linux|gh|compare <fixture>...
fixtures/<name>/wu.json (optional):
  "extra": {"path": "text" | {"text": "...", "mode": "100755"}}
                      blob written with hash-object --no-filters (CRLF, mixed, no final newline kept),
                      added with update-index --cacheinfo (names NTFS cannot hold, long paths)
  "no_win": true      skip the Windows lci leg (the host cannot check the tree out)
  "no_linux": true    skip the WSL lci leg
  "gh_timeout": s     wait for GitHub runs (default 3600)
difftest.json keys (exec, symlinks, lci_args, ignore_markers) work as in difftest.py.
"""
import json, os, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as d  # noqa: E402

os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def wcfg(name):
    p = os.path.join(d.ROOT, 'fixtures', name, 'wu.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def publish(name):
    src = os.path.join(d.ROOT, 'fixtures', name)
    tmp = tempfile.mkdtemp(prefix='wufx-')
    shutil.copytree(src, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('wu.json'))
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(d.ROOT, '.gitattributes'), tmp)
    x = wcfg(name)
    g = ['git', '-c', 'core.protectNTFS=false', '-c', 'core.longpaths=true', '-C', tmp]
    d.sh(g + ['init', '-q', '-b', 'fx/' + name])
    d.sh(g + ['config', 'core.autocrlf', 'false'])
    d.sh(g + ['add', '-A'])
    c = d.cfg(name)
    for f in c.get('exec', []):
        d.sh(g + ['update-index', '--chmod=+x', f])
    for link, target in c.get('symlinks', {}).items():
        blob = subprocess.run(g + ['hash-object', '-w', '--stdin'], input=target, check=True,
                              capture_output=True, text=True).stdout.strip()
        d.sh(g + ['update-index', '--add', '--cacheinfo', '120000,' + blob + ',' + link])
    for p, v in x.get('extra', {}).items():
        if isinstance(v, str):
            v = {'text': v}
        blob = subprocess.run(g + ['hash-object', '-w', '--no-filters', '--stdin'], input=v['text'].encode('utf-8'),
                              check=True, capture_output=True).stdout.decode().strip()
        d.sh(g + ['update-index', '--add', '--cacheinfo', v.get('mode', '100644') + ',' + blob + ',' + p])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    subprocess.run(g + ['commit', '-qm', 'fixture ' + name], check=True, env=env)
    sha = d.sh(g + ['rev-parse', 'HEAD']).strip()
    for attempt in range(3):
        try:
            d.sh(['git', '-C', tmp, 'push', '-q', '--force', '--no-verify', d.URL, 'fx/' + name])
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
    d.gh(name, timeout=wcfg(name).get('gh_timeout', 3600))


def legs(n):
    x = wcfg(n)
    fs = [gh]
    if not x.get('no_win'):
        fs.append(d.win)
    if not x.get('no_linux'):
        fs.append(d.linux)
    return fs


def run_all(names, pub=True):
    for n in names:
        if pub:
            publish(n)
    # One lci leg at a time per host (low memory): Windows and WSL legs run one fixture after another.
    def host(fn):
        for n in names:
            if fn in legs(n):
                try:
                    fn(n)
                except Exception as e:
                    print('ERROR', fn.__name__, n, e)
    with cf.ThreadPoolExecutor(3) as ex:
        futs = [ex.submit(host, d.win), ex.submit(host, d.linux)] + [ex.submit(gh, n) for n in names]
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
    elif cmd == 'rest':
        run_all(names, pub=False)
    else:
        for n in names:
            {'publish': publish, 'gh': gh, 'win': d.win, 'linux': d.linux, 'compare': d.compare}[cmd](n)
