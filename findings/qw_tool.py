#!/usr/bin/env python3
"""QW helper (copy of uv_tool.py): run setup-bun / psf/black / setup-uv fixtures with lci on a PRIVATE tool cache on both hosts.

usage: python findings/uv_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/uv_tool.py local <fx>...   win+linux only (fixture already published), then compare
       python findings/uv_tool.py win <fx>...     windows only (+ compare)
       python findings/uv_tool.py linux <fx>...   linux only (+ compare)
       python findings/uv_tool.py wipe            delete both private caches

Windows private cache: %TEMP%\\qw-tc ; WSL private cache: /tmp/qw-tc. WSL legs get /tmp/qw-bun (bun 1.4.5) first on PATH.
Windows legs run without CLAUDECODE/CLAUDE_* (bun test prints agent output with it, yl.md) and with
no ...\\WindowsApps entry on PATH (the python3 Store stub makes every psf/black step fail on 5b2d0a9, #369).
Before each lci run the free commit memory is checked (stop under 1500 MB). Home paths that the fixtures
must not touch are listed before and after each local run; new or changed entries are printed.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

WIN_TC = os.path.join(tempfile.gettempdir(), 'qw-tc')
WSL_TC = '/tmp/qw-tc'
BUN_SH = h.wsl_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qw_bun_wsl.sh'))  # installs bun 1.4.5 in /tmp/qw-bun
GITCFG = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
os.environ.update(GITCFG)
HOME = os.path.expanduser('~')
LAD = os.environ.get('LOCALAPPDATA', '')
WIN_WATCH = [os.path.join(HOME, '.bun'), os.path.join(HOME, '.bunfig.toml'), os.path.join(HOME, '.npmrc'),
             os.path.join(HOME, '.cache', 'black'), os.path.join(LAD, 'black'), os.path.join(LAD, 'pip', 'Cache')]
WSL_WATCH = '~/.bun ~/.bunfig.toml ~/.npmrc ~/.cache/black ~/.cache/pip'


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def mem_gate():
    mb = free_mb()
    print('free commit memory MB:', mb, flush=True)
    if mb < 1500:
        sys.exit('MEMORY: under 1500 MB free; wait and rerun')


def wsl(cmd, capture=False):
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    r = subprocess.run(['wsl', '-d', h.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=not capture, env=env,
                       capture_output=capture, text=True, encoding='utf-8', errors='replace')
    return r.stdout if capture else None


def snap():
    s = {}
    for p in WIN_WATCH:
        if os.path.isfile(p):
            s['W:' + p] = os.stat(p).st_mtime
        for d, _, fs in os.walk(p):
            s['W:' + d] = os.stat(d).st_mtime
            for f in fs:
                q = os.path.join(d, f)
                try:
                    s['W:' + q] = os.stat(q).st_mtime
                except OSError:
                    pass
    out = wsl(f'for p in {WSL_WATCH}; do [ -e "$p" ] && find "$p" -printf "%p\\t%T@\\n"; done; true', capture=True)
    for line in out.splitlines():
        if '\t' in line:
            p, t = line.rsplit('\t', 1)
            s['L:' + p] = float(t)
    return s


def report_home(before, after, tag):
    new = [k for k in after if k not in before]
    chg = [k for k in after if k in before and after[k] != before[k]]
    gone = [k for k in before if k not in after]
    print(f'HOME[{tag}]: new={len(new)} changed={len(chg)} removed={len(gone)}')
    for k in (new + chg)[:40]:
        print('  ', 'NEW' if k in new else 'CHG', k.replace(HOME, '~'))


def win_env():
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('CLAUDE')}
    parts = [p for p in env.get('PATH', '').split(os.pathsep) if not p.rstrip('\\').lower().endswith('windowsapps')]
    env['PATH'] = os.pathsep.join(parts)
    env['LCI_TOOL_CACHE'] = WIN_TC
    return env


def win(name):
    mem_gate()
    saved, new = dict(os.environ), win_env()
    os.environ.clear()
    os.environ.update(new)
    try:
        h.win(name)
    finally:
        os.environ.clear()
        os.environ.update(saved)


def linux(name):
    mem_gate()
    m = h.meta(name)
    out = h.wsl_path(os.path.join(h.out_dir(name), 'linux.json'))
    script = h.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in h.cfg(name).get('lci_args', []))
    git = ' '.join(f'export {k}={v};' for k, v in GITCFG.items())
    wsl(f'set -e; mkdir -p {WSL_TC}; export PATH=/tmp/qw-bun:{h.LINUX_PATH}; test -x /tmp/qw-bun/bun || bash {BUN_SH}; export DIFFTEST_WORK=$HOME/difftest-work; '
        f'export LCI_TOOL_CACHE={WSL_TC}; {git} '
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
    for n in names:
        if cmd == 'run':
            h.publish(n)
        before = snap()
        if cmd in ('run', 'local', 'win'):
            try:
                win(n)
            except SystemExit:
                raise
            except Exception as e:  # keep going to the linux leg
                print('win failed', n, e)
        if cmd in ('run', 'local', 'linux'):
            try:
                linux(n)
            except Exception as e:
                print('linux failed', n, e)
        report_home(before, snap(), n)
    for n in names:
        if cmd == 'run':
            h.gh(n)
        h.compare(n)


if __name__ == '__main__':
    main()
