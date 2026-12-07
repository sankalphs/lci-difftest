#!/usr/bin/env python3
"""XE: run fixtures with lci in WSL on a Windows drive (/mnt/<d>/..., drvfs) and compare with GitHub.

Usage (from D:\\Coding\\lci-difftest):
  python harness/xe_mnt.py all <fixture>...      publish (+xe_files), gh, linux (ext4), mnt, [win], compare
  python harness/xe_mnt.py publish|mnt|cmp <fixture>...
  python harness/xe_mnt.py mnt-args <label> <lci args...> -- <fixture>...   extra mnt leg, out/<name>/<label>/
Env XE_MNT_WORK: the /mnt work dir (default: the XE scratchpad on C:).
fixtures/<name>/difftest.json may add:
  "xe_files": {"path": "content"}  index entries added without a work tree file (names invalid on NTFS)
  "xe_no_win": true                 skip the Windows lci leg (a Windows clone cannot check out the names)
Reports: out/<name>/report.md (ext4 + win, from difftest.compare) and out/<name>/<label>/report.md (mnt).
"""
import json, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import difftest as d  # noqa: E402

MNT_WORK = os.environ.get('XE_MNT_WORK') or (
    '/mnt/c/Users/sanka/AppData/Local/Temp/claude/ce282ed2767886a2/'
    '512b7b0d-603a-444e-b970-8faad60a6be3/scratchpad/xe/work')


def publish(name):
    files = d.cfg(name).get('xe_files')
    if not files:
        return d.publish(name)
    # As difftest.publish, plus index-only entries (core.protectNTFS off: names never touch this disk).
    src = os.path.join(d.ROOT, 'fixtures', name)
    tmp = tempfile.mkdtemp(prefix='fx-')
    shutil.copytree(src, tmp, dirs_exist_ok=True)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(d.ROOT, '.gitattributes'), tmp)
    g = ['git', '-c', 'core.protectNTFS=false', '-c', 'core.longpaths=true', '-C', tmp]
    d.sh(g + ['init', '-q', '-b', 'fx/' + name])
    d.sh(g + ['config', 'core.autocrlf', 'false'])
    d.sh(g + ['config', 'core.ignorecase', 'false'])
    d.sh(g + ['add', '-A'])
    c = d.cfg(name)
    for f in c.get('exec', []):
        d.sh(g + ['update-index', '--chmod=+x', f])
    for path, content in files.items():
        blob = subprocess.run(g + ['hash-object', '-w', '--stdin'], input=content, check=True,
                              capture_output=True, text=True).stdout.strip()
        d.sh(g + ['update-index', '--add', '--cacheinfo', '100644,' + blob + ',' + path])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    subprocess.run(g + ['commit', '-qm', 'fixture ' + name], check=True, env=env)
    sha = d.sh(g + ['rev-parse', 'HEAD']).strip()
    for attempt in range(3):
        try:
            d.sh(['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q', '--force', d.URL, 'fx/' + name])
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
    import time
    json.dump({'name': name, 'branch': 'fx/' + name, 'sha': sha, 'pushed': time.time()},
              open(os.path.join(d.out_dir(name), 'meta.json'), 'w'), indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print('published', name, sha)


def mnt(name, label='mnt', extra=()):
    m = d.meta(name)
    sub = os.path.join(d.out_dir(name), label)
    os.makedirs(sub, exist_ok=True)
    out = d.wsl_path(os.path.join(sub, 'linux.json'))
    script = d.wsl_path(os.path.join(d.ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in list(d.cfg(name).get('lci_args', [])) + list(extra))
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK={MNT_WORK}; mkdir -p {MNT_WORK}; cd ~; '
           f"python3 '{script}' '{d.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print(label, name, 'done')


def cmp(name, label='mnt'):
    sub = os.path.join(d.out_dir(name), label)
    shutil.copy(os.path.join(d.out_dir(name), 'gh.json'), os.path.join(sub, 'gh.json'))
    real = d.out_dir
    d.out_dir = lambda n: sub
    try:
        d.compare(name)
    finally:
        d.out_dir = real


def run_all(names):
    for n in names:
        publish(n)
    for n in names:
        if not d.cfg(n).get('xe_no_win'):
            try:
                d.win(n)
            except Exception as e:
                print('ERROR win', n, e)
        for f in (d.linux, mnt):  # one WSL leg at a time
            try:
                f(n)
            except Exception as e:
                print('ERROR', f.__name__, n, e)
    for n in names:
        d.gh(n)
        d.compare(n)
        cmp(n)


if __name__ == '__main__':
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(rest)
    elif cmd == 'mnt-args':
        label, i = rest[0], rest.index('--')
        for n in rest[i + 1:]:
            mnt(n, label, rest[1:i])
            cmp(n, label)
    else:
        for n in rest:
            {'publish': publish, 'mnt': mnt, 'cmp': cmp}[cmd](n)
