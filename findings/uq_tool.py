#!/usr/bin/env python3
"""UQ helper: run fixtures with lci on a PRIVATE tool cache (LCI_TOOL_CACHE) on both hosts.

usage: python findings/uq_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/uq_tool.py local <fx>...   win+linux only (fixture already published), then compare
       python findings/uq_tool.py win <fx>... | linux <fx>...
       python findings/uq_tool.py wipe            delete both private caches

Windows private cache: %TEMP%\\uq-tc ; WSL private cache: /var/tmp/uq-tc (disk, not tmpfs).
Seeds are copied (read-only use) from the shared caches; anything else is downloaded into the private cache.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

WIN_TC = os.path.join(tempfile.gettempdir(), 'uq-tc')
WSL_TC = '/var/tmp/uq-tc'
WIN_SHARED = os.path.join(os.environ['LOCALAPPDATA'], 'lci', 'toolcache')
SEED_WIN = ['node/24.22.3', 'go/1.21.13', 'python/cpython-3.13.7+freethreaded-windows-x86_64-none']
SEED_WSL = ['node/24.23.0', 'go/1.21.13', 'python/cpython-3.11.18-linux-x86_64-gnu',
            'python/cpython-3.13.18+freethreaded-linux-x86_64-gnu']


def wsl(cmd):
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', h.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)


def seed_win():
    for v in SEED_WIN:
        dst = os.path.join(WIN_TC, *v.split('/'))
        if not os.path.exists(dst):
            shutil.copytree(os.path.join(WIN_SHARED, *v.split('/')), dst, symlinks=True)


def free_mb():
    r = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip())
    except ValueError:
        return 0


def mem_gate(what):
    """Wait (up to 30 min) until free commit memory is at least 1500 MB; log it."""
    import time
    for _ in range(60):
        mb = free_mb()
        print(f'mem before {what}: {mb} MB', flush=True)
        if mb >= 1500:
            return
        time.sleep(30)


def win(name):
    mem_gate('win ' + name)
    seed_win()
    os.environ['LCI_TOOL_CACHE'] = WIN_TC
    try:
        h.win(name)
    finally:
        del os.environ['LCI_TOOL_CACHE']


def linux(name):
    mem_gate('linux ' + name)
    m = h.meta(name)
    out = h.wsl_path(os.path.join(h.out_dir(name), 'linux.json'))
    script = h.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in h.cfg(name).get('lci_args', []))
    seed = ''.join(f'[ -d {WSL_TC}/{v} ] || {{ mkdir -p {WSL_TC}/{os.path.dirname(v)}; '
                   f'cp -a "$HOME/.cache/lci/toolcache/{v}" {WSL_TC}/{os.path.dirname(v)}/; }}; ' for v in SEED_WSL)
    wsl(f'set -e; {seed}export PATH={h.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; '
        f'export LCI_TOOL_CACHE={WSL_TC}; '
        f"cd ~; python3 '{script}' '{h.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    print('linux', name, 'done (private tool cache)')


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'wipe':
        shutil.rmtree(WIN_TC, ignore_errors=True)
        wsl(f'rm -rf {WSL_TC}')
        return
    if cmd not in ('run', 'local', 'win', 'linux'):
        sys.exit(__doc__)
    if cmd == 'run':
        for n in names:
            h.publish(n)
    for n in names:
        if cmd in ('run', 'local', 'win'):
            try:
                win(n)
            except Exception as e:  # keep going to the linux leg
                print('win failed', n, e)
        if cmd in ('run', 'local', 'linux'):
            try:
                linux(n)
            except Exception as e:
                print('linux failed', n, e)
    for n in names:
        if cmd == 'run':
            h.gh(n)
        h.compare(n)


if __name__ == '__main__':
    main()
