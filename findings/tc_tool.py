#!/usr/bin/env python3
"""TC driver: harness publish/gh/compare, lci legs with a private LCI_ACTIONS_DIR and LCI_STATE_DIR.

  tc_tool.py all <fixture>...     publish, win, linux, gh, compare (one lci run at a time)
  tc_tool.py all2 <fixture>...    as all, but each lci leg runs twice in the same clone path (slot reuse);
                                  the first result is kept as windows1.json / linux1.json, the second is compared
  tc_tool.py win|win2|linux|linux2|gh|compare|publish <fixture>...
Windows: %TEMP%/tc/{actions,state,work}. WSL: /tmp/tc/{actions,state,work}. Delete with: tc_tool.py clean
A failed clone (names Windows cannot hold) is recorded as {"error": "clone: ..."} in windows.json.
"""
import json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as H  # noqa: E402

TMP = os.path.join(tempfile.gettempdir(), 'tc')
GITCFG = dict(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
WSL_SH = os.path.join(TMP, 'wsl_run.sh')


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def wait_mem():
    t0 = time.time()
    while (m := free_mb()) < 1500:
        print(f'[mem] free commit {m} MB < 1500, waiting', flush=True)
        time.sleep(30)
    if time.time() - t0 > 5:
        print(f'[mem] waited {int(time.time() - t0)} s', flush=True)
    print(f'[mem] free commit {m} MB', flush=True)


def win(name, keep=None):
    wait_mem()
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'windows.json')
    env = dict(os.environ, **GITCFG, LCI_ACTIONS_DIR=os.path.join(TMP, 'actions'),
               LCI_STATE_DIR=os.path.join(TMP, 'state'), DIFFTEST_WORK=os.path.join(TMP, 'work'),
               PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    p = subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'local.py'), H.URL, m['branch'], m['sha'], out]
                       + H.cfg(name).get('lci_args', []), env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if p.returncode != 0:
        json.dump({'host': 'win32', 'exit': None, 'seconds': 0, 'jobs': {}, 'gaps': [], 'skipped_actions': [],
                   'error': {'code': 'difftest.clone_failed', 'message': (p.stderr or p.stdout)[-1500:]}}, open(out, 'w', encoding='utf-8'), indent=1)
        print('win', name, 'local.py failed (recorded)', flush=True)
        return
    if keep:
        shutil.copy(out, os.path.join(H.out_dir(name), keep))
    print('win', name, 'done', flush=True)


def linux(name, keep=None):
    wait_mem()
    os.makedirs(TMP, exist_ok=True)
    with open(WSL_SH, 'w', newline='\n') as f:
        f.write('#!/bin/bash\n'
                f'export PATH={H.LINUX_PATH}\n'
                'export DIFFTEST_WORK=/tmp/tc/work LCI_ACTIONS_DIR=/tmp/tc/actions LCI_STATE_DIR=/tmp/tc/state\n'
                'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576\n'
                'mkdir -p /tmp/tc && cd /tmp/tc || exit 1\nexec python3 "$@"\n')
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'linux.json')
    args = [H.wsl_path(os.path.join(ROOT, 'harness', 'local.py')), H.URL, m['branch'], m['sha'],
            H.wsl_path(out)] + H.cfg(name).get('lci_args', [])
    subprocess.run(['wsl', '-d', H.DISTRO, 'bash', H.wsl_path(WSL_SH)] + args, check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    if keep:
        shutil.copy(out, os.path.join(H.out_dir(name), keep))
    print('linux', name, 'done', flush=True)


def win2(name):
    win(name, keep='windows1.json')
    win(name)


def linux2(name):
    linux(name, keep='linux1.json')
    linux(name)


def clean():
    subprocess.run(['wsl', '-d', H.DISTRO, 'rm', '-rf', '/tmp/tc'])
    H.rmtree_rw(TMP)
    print('cleaned', TMP, 'and WSL /tmp/tc')


def run_all(names, twice=False):
    for n in names:
        if not os.path.exists(os.path.join(ROOT, 'fixtures', n, 'wsl-published')):
            H.publish(n)
    for n in names:
        for f in (win2 if twice else win, linux2 if twice else linux):
            try:
                f(n)
            except subprocess.CalledProcessError as e:
                print(f.__name__, 'failed', n, e, flush=True)
    for n in names:
        H.gh(n)
        H.compare(n)


if __name__ == '__main__':
    os.environ.update(GITCFG)
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'clean':
        clean()
    elif cmd in ('all', 'all2'):
        run_all(names, twice=cmd == 'all2')
    else:
        for n in names:
            {'win': win, 'win2': win2, 'linux': linux, 'linux2': linux2, 'gh': H.gh, 'compare': H.compare,
             'publish': H.publish}[cmd](n)
