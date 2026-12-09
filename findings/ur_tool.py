#!/usr/bin/env python3
"""UR helper: run a fixture with lci on a PRIVATE tool cache (LCI_TOOL_CACHE) on both hosts.

usage: python findings/ur_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/ur_tool.py local <fx>...   win+linux only (fixture already published), then compare
       python findings/ur_tool.py win <fx>...     windows only (+ compare)
       python findings/ur_tool.py linux <fx>...   linux only (+ compare)
       python findings/ur_tool.py check           left-over processes and RUNNER_TEMP dirs (ur-mark-*) on both hosts
       python findings/ur_tool.py wipe            delete both private caches

Windows private cache: %TEMP%\\ur-tc ; WSL private cache: /tmp/ur-tc.
Only the node 24 runtime entry is copied from the shared cache.
Every git/lci call gets http.postBuffer=1 MiB (GIT_CONFIG_COUNT), see #571.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

WIN_TC = os.path.join(tempfile.gettempdir(), 'ur-tc')
WSL_TC = '/tmp/ur-tc'
WIN_SHARED = os.path.join(os.environ['LOCALAPPDATA'], 'lci', 'toolcache')
SEED_WIN = ['24.22.3']
SEED_WSL = ['24.23.0']
GITCFG = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
os.environ.update(GITCFG)
GITCFG_SH = ' '.join(f'export {k}={v};' for k, v in GITCFG.items())

WIN_CHECK = r'''
$t = [IO.Path]::GetTempPath()
Get-ChildItem $t -Directory -Filter 'lci-*' -ErrorAction SilentlyContinue | ForEach-Object {
  $m = Get-ChildItem $_.FullName -Directory -Filter 'ur-mark-*' -ErrorAction SilentlyContinue
  if ($m) { $s = (Get-ChildItem $_.FullName -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
            'LEFT ' + $_.Name + ' ' + ($m.Name -join ',') + ' bytes=' + $s }
}
Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.Name -ne 'powershell.exe' } | Where-Object { $_.ExecutablePath -like '*\Temp\lci-*' -or $_.CommandLine -like '*\Temp\lci-*ur-*' } |
  ForEach-Object { 'PROC ' + $_.ProcessId + ' ' + $_.Name + ' ' + $_.ExecutablePath }
'''

WSL_CHECK = (r'for d in /tmp/lci-*; do ls -d "$d"/ur-mark-* >/dev/null 2>&1 && echo "LEFT $d $(ls -d "$d"/ur-mark-* | xargs -n1 basename | tr "\n" ,) $(du -sh "$d" | cut -f1)"; done; '
             r'ps -eo pid,pgid,sid,etimes,args | grep -E "/tmp/lci-[^ ]*/ur-|ur-dn/dotnet" | grep -v grep | cut -c1-220 | sed "s/^/PROC /"; true')


def wsl(cmd):
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', h.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)


def seed_win():
    for v in SEED_WIN:
        dst = os.path.join(WIN_TC, 'node', v)
        if not os.path.exists(dst):
            shutil.copytree(os.path.join(WIN_SHARED, 'node', v), dst, symlinks=True)


def win(name):
    seed_win()
    os.environ['LCI_TOOL_CACHE'] = WIN_TC
    try:
        h.win(name)
    finally:
        del os.environ['LCI_TOOL_CACHE']


def linux(name):
    m = h.meta(name)
    out = h.wsl_path(os.path.join(h.out_dir(name), 'linux.json'))
    script = h.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in h.cfg(name).get('lci_args', []))
    vs = ' '.join(SEED_WSL)
    seed = (f'mkdir -p {WSL_TC}/node; for v in {vs}; do [ -d {WSL_TC}/node/$v ] || '
            f'cp -a "$HOME/.cache/lci/toolcache/node/$v" {WSL_TC}/node/; done; ')
    wsl(f'set -e; {seed}export PATH={h.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; '
        f'export LCI_TOOL_CACHE={WSL_TC}; {GITCFG_SH} '
        f"cd ~; python3 '{script}' '{h.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    print('linux', name, 'done (private tool cache)')


def check():
    print('== windows')
    subprocess.run(['powershell.exe', '-NoProfile', '-Command', WIN_CHECK])
    print('== wsl')
    wsl(WSL_CHECK)


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'wipe':
        shutil.rmtree(WIN_TC, ignore_errors=True)
        wsl(f'rm -rf {WSL_TC}')
        return
    if cmd == 'check':
        check()
        return
    if cmd not in ('run', 'local', 'win', 'linux'):
        sys.exit(__doc__)
    for n in names:
        if cmd == 'run':
            h.publish(n)
        if cmd in ('run', 'local', 'win'):
            try:
                win(n)
            except Exception as e:  # keep going to the linux leg
                print('win failed', n, e)
            check()
        if cmd in ('run', 'local', 'linux'):
            try:
                linux(n)
            except Exception as e:
                print('linux failed', n, e)
            check()
        if cmd == 'run':
            h.gh(n)
        h.compare(n)


if __name__ == '__main__':
    main()
