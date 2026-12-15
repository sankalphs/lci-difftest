#!/usr/bin/env python3
"""TD driver: push-payload fixtures built from raw commit objects; lci legs with private state dirs.

  qy_tool.py publish|win|linux|gh|compare <fixture>...
  qy_tool.py run <fixture>...      publish, win, linux, gh, compare (one lci run at a time)
  qy_tool.py clean                 delete %TEMP%/td and WSL /tmp/qy-td
fixtures/<name>/td.json: {"plan": "ffmix" | "new", "msg": ..., "date": ..., "cdate": ...}
  ffmix : branch first pushed at c0 (no workflows), then fast-forwarded to a merge with 7 new commits
          (interleaved dates, odd messages, an encoding header, invalid UTF-8, an empty message).
          lci sees origin/<branch> = c0 (U_BEFORE).
  new   : one root commit (message/dates from td.json "msg", "date", "cdate") on a new branch;
          a pre-1970 date is written with hash-object --literally (GitHub refuses it: badDate)
Windows: %TEMP%/td/{actions,state,work}. WSL: /tmp/qy-td/{actions,state,work}.
All test commits use the dummy identity fx <fx@example.invalid>.
"""
import datetime, json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as H  # noqa: E402

TMP = os.path.join(tempfile.gettempdir(), 'qy-scratch', 'td')
GITCFG = dict(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
WSL_SH = os.path.join(TMP, 'wsl_run.sh')
EMAIL = b'fx@example.invalid'


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def check_mem():
    m = free_mb()
    print(f'[mem] free commit {m} MB', flush=True)
    if m < 1500:
        sys.exit(f'[mem] free commit {m} MB < 1500: wait and rerun')


def git(repo, *a, inp=None, env=None):
    p = subprocess.run(['git', '-C', repo] + list(a), input=inp, capture_output=True, check=True,
                       env=dict(os.environ, **(env or {})))
    return p.stdout.decode('utf-8', 'replace').strip()


def ts(iso):
    d = datetime.datetime.fromisoformat(iso)
    off = d.utcoffset()
    mins = int(off.total_seconds() // 60)
    sign = '-' if mins < 0 else '+'
    mins = abs(mins)
    return f'{int(d.timestamp())} {sign}{mins // 60:02d}{mins % 60:02d}'.encode()


class Repo:
    def __init__(self):
        os.makedirs(TMP, exist_ok=True)
        self.dir = tempfile.mkdtemp(prefix='repo-', dir=TMP)
        git(self.dir, 'init', '-q')
        self.index = os.path.join(self.dir, '.git', 'td-index')

    def tree(self, files):
        if os.path.exists(self.index):
            os.remove(self.index)
        lines = []
        for rel, data in sorted(files.items()):
            sha = git(self.dir, 'hash-object', '-w', '--stdin', inp=data)
            lines.append(f'100644 {sha}\t{rel}\n')
        env = {'GIT_INDEX_FILE': self.index}
        git(self.dir, 'update-index', '--add', '--index-info', inp=''.join(lines).encode(), env=env)
        return git(self.dir, 'write-tree', env=env)

    def commit(self, files, parents, msg, date, name=b'fx', encoding=None, cdate=None):
        t = self.tree(files)
        hdr = [b'tree ' + t.encode()] + [b'parent ' + p.encode() for p in parents]
        hdr.append(b'author ' + name + b' <' + EMAIL + b'> ' + ts(date))
        hdr.append(b'committer ' + name + b' <' + EMAIL + b'> ' + ts(cdate or date))
        if encoding:
            hdr.append(b'encoding ' + encoding)
        body = b'\n'.join(hdr) + b'\n\n' + msg
        lit = ['--literally'] if ts(date).startswith(b'-') else []  # pre-1970: git refuses the date
        return git(self.dir, 'hash-object', '-t', 'commit', '-w', *lit, '--stdin', inp=body)

    def push(self, *specs):
        for attempt in range(3):
            try:
                git(self.dir, '-c', 'http.postBuffer=1048576', 'push', '-q', '--force', H.URL, *specs)
                return
            except subprocess.CalledProcessError as e:
                if attempt == 2:
                    raise RuntimeError(e.stderr.decode('utf-8', 'replace'))
                time.sleep(10)


def src_files(name):
    s = os.path.join(ROOT, 'fixtures', name)
    out = {'.gitattributes': open(os.path.join(ROOT, '.gitattributes'), 'rb').read()}
    for root, _dirs, files in os.walk(s):
        for f in files:
            if f in ('td.json', 'difftest.json'):
                continue
            p = os.path.join(root, f)
            out[os.path.relpath(p, s).replace('\\', '/')] = open(p, 'rb').read()
    return out


def plan_ffmix(name, r, b):
    base = {'data/fixture.txt': name.encode() + b'\n'}
    c0 = r.commit(base, [], b'c0 base\n', '2026-01-01T00:00:00+00:00')
    r.push(f'{c0}:refs/heads/{b}')
    main = dict(base, **src_files(name))
    a1 = r.commit(dict(main, **{'data/a1.txt': b'a1\n'}), [c0], b'a1 trailing blanks \t \n\n  \n',
                  '2026-01-10T10:00:00+05:30')
    side = dict(base, **{'data/b1.txt': b'b1\n'})
    b1 = r.commit(side, [c0], b'b1 lt <b>&amp; "q" back\\slash\n\nbody \xe2\x80\xa8 ls \xe2\x80\xa9 ps \x7f del\n',
                  '2026-02-10T10:00:00-08:00')
    main['data/a2.txt'] = b'a2\n'
    a2 = r.commit(main, [a1], b'a2 cr only\rsecond\r\n\r\n', '2026-03-10T10:00:00+00:00')
    side['data/b2.txt'] = b'b2\n'
    b2 = r.commit(side, [b1], b'\n\nb2 leading blank lines, year 2040\n', '2040-04-10T10:00:00+14:00')
    main['data/a3.txt'] = b'a3\n'
    a3 = r.commit(main, [a2], b'a3 latin1 caf\xe9 na\xefve\n', '2026-05-10T10:00:00+05:45',
                  name=b'fx Jos\xe9', encoding=b'ISO-8859-1')
    main['data/a4.txt'] = b'a4\n'
    a4 = r.commit(main, [a3], b'a4 invalid utf8 \xff\xfe caf\xe9 end\n', '2026-06-10T10:00:00-03:30',
                  name=b'fx bad \xff')
    side['data/b3.txt'] = b'b3\n'
    b3 = r.commit(side, [b2], b'', '2026-06-20T10:00:00+02:00')
    m = r.commit(dict(main, **side), [a4, b3], 'Merge side ✓ tab\there\n\nmerge body\n'.encode(),
                 '2026-07-10T10:00:00+01:00')
    time.sleep(5)
    r.push(f'{m}:refs/heads/{b}')
    return m, {'before': c0, 'a1': a1, 'b1': b1, 'a2': a2, 'b2': b2, 'a3': a3, 'a4': a4, 'b3': b3, 'm': m}


def plan_new(name, r, b, c):
    files = dict(src_files(name), **{'data/fixture.txt': name.encode() + b'\n'})
    msg = c.get('msg', 'td new').encode('utf-8')
    sha = r.commit(files, [], msg, c.get('date', '2026-01-01T00:00:00+00:00'), cdate=c.get('cdate'))
    r.push(f'{sha}:refs/heads/{b}')
    return sha, {}


def publish(name):
    c = json.load(open(os.path.join(ROOT, 'fixtures', name, 'td.json'), encoding='utf-8'))
    b = 'fx/' + name
    r = Repo()
    if c['plan'] == 'ffmix':
        sha, info = plan_ffmix(name, r, b)
    else:
        sha, info = plan_new(name, r, b, c)
    H.rmtree_rw(r.dir)
    json.dump({'name': name, 'branch': b, 'sha': sha, 'pushed': time.time(), 'u': info},
              open(os.path.join(H.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, sha[:10], flush=True)


def before_of(name):
    return (H.meta(name).get('u') or {}).get('before') or ''


def win(name):
    check_mem()
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'windows.json')
    env = dict(os.environ, **GITCFG, LCI_ACTIONS_DIR=os.path.join(TMP, 'actions'),
               LCI_STATE_DIR=os.path.join(TMP, 'state'), DIFFTEST_WORK=os.path.join(TMP, 'work'),
               U_BEFORE=before_of(name))
    subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'u_local.py'), H.URL, m['branch'], m['sha'], out]
                   + H.cfg(name).get('lci_args', []), env=env, check=True)
    print('win', name, 'done', flush=True)


def linux(name):
    check_mem()
    os.makedirs(TMP, exist_ok=True)
    with open(WSL_SH, 'w', newline='\n') as f:
        f.write('#!/bin/bash\n'
                f'export PATH={H.LINUX_PATH}\n'
                'export DIFFTEST_WORK=/tmp/qy-td/work LCI_ACTIONS_DIR=/tmp/qy-td/actions LCI_STATE_DIR=/tmp/qy-td/state\n'
                'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576\n'
                'export U_BEFORE="$1"; shift\n'
                'mkdir -p /tmp/qy-td && cd /tmp/qy-td || exit 1\nexec python3 "$@"\n')
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'linux.json')
    args = [before_of(name) or '', H.wsl_path(os.path.join(ROOT, 'harness', 'u_local.py')), H.URL, m['branch'],
            m['sha'], H.wsl_path(out)] + H.cfg(name).get('lci_args', [])
    subprocess.run(['wsl', '-d', H.DISTRO, 'bash', H.wsl_path(WSL_SH)] + args, check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', name, 'done', flush=True)


def clean():
    subprocess.run(['wsl', '-d', H.DISTRO, 'rm', '-rf', '/tmp/qy-td'])
    H.rmtree_rw(TMP)
    print('cleaned', TMP, 'and WSL /tmp/qy-td')


if __name__ == '__main__':
    os.environ.update(GITCFG)
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'clean':
        clean()
    elif cmd == 'run':
        for n in names:
            publish(n)
        for n in names:
            for f in (win, linux):
                try:
                    f(n)
                except subprocess.CalledProcessError as e:
                    print(f.__name__, 'failed', n, e, flush=True)
        for n in names:
            H.gh(n)
            H.compare(n)
    else:
        for n in names:
            {'win': win, 'linux': linux, 'gh': H.gh, 'compare': H.compare, 'publish': publish}[cmd](n)
