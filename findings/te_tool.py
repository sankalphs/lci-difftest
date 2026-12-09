"""TE driver: like `difftest.py all`, but one lci run at a time, private lci state dirs, memory check.

python findings/te_tool.py all|win|linux|gh|compare|publish <fixture>...
Windows: LCI_STATE_DIR/LCI_ACTIONS_DIR/DIFFTEST_WORK under %TEMP%/te-*.
WSL: the same under /tmp/te-*. Waits while free commit memory < 1500 MB.
"""
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import difftest as H  # noqa: E402

TMP = tempfile.gettempdir()
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    try:
        return int(out)
    except ValueError:
        return 0


def wait_mem():
    t0 = time.time()
    while True:
        f = free_mb()
        if f >= 1500:
            if time.time() - t0 > 5:
                print(f'memory: waited {int(time.time() - t0)} s, now {f} MB', flush=True)
            return
        print(f'memory: {f} MB free, waiting', flush=True)
        time.sleep(30)


def win(name):
    wait_mem()
    env = dict(os.environ, **GITENV)
    env['LCI_STATE_DIR'] = os.path.join(TMP, 'te-state')
    env['LCI_ACTIONS_DIR'] = os.path.join(TMP, 'te-actions')
    env['DIFFTEST_WORK'] = os.path.join(TMP, 'te-work')
    env['PATH'] = os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'windows.json')
    subprocess.run([sys.executable, os.path.join(H.ROOT, 'harness', 'local.py'), H.URL, m['branch'], m['sha'], out]
                   + H.cfg(name).get('lci_args', []), check=True, env=env)
    print('win', name, 'done', flush=True)


def linux(name):
    wait_mem()
    m = H.meta(name)
    out = H.wsl_path(os.path.join(H.out_dir(name), 'linux.json'))
    script = H.wsl_path(os.path.join(H.ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in H.cfg(name).get('lci_args', []))
    cmd = (f'export PATH={H.LINUX_PATH}; export DIFFTEST_WORK=/tmp/te-work; '
           'export LCI_STATE_DIR=/tmp/te-state LCI_ACTIONS_DIR=/tmp/te-actions; '
           'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; cd /tmp || exit 1; '
           f"python3 '{script}' '{H.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', H.DISTRO, '--cd', '/tmp', '-e', 'bash', '-c', cmd], check=True, env=env)
    print('linux', name, 'done', flush=True)


def publish(name):
    os.environ.update(GITENV)
    H.publish(name)


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    steps = {'publish': [publish], 'win': [win], 'linux': [linux], 'gh': [H.gh], 'compare': [H.compare],
             'all': [publish, win, linux, H.gh, H.compare], 'local': [win, linux, H.compare]}[cmd]
    for f in steps:
        for n in names:
            try:
                f(n)
            except Exception as e:  # keep going
                print('ERROR', f.__name__, n, e, flush=True)


if __name__ == '__main__':
    main()
