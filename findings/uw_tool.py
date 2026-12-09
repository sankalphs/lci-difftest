#!/usr/bin/env python3
"""UW helper: run fixtures with lci on a PRIVATE tool cache (LCI_TOOL_CACHE) on both hosts.

usage: python findings/uw_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/uw_tool.py local <fx>...   win+linux only (fixture already published), then compare
       python findings/uw_tool.py win <fx>...     windows only (+ compare)
       python findings/uw_tool.py linux <fx>...   linux only (+ compare)
       python findings/uw_tool.py gh <fx>...      wait for GitHub, then compare
       python findings/uw_tool.py wipe            delete both private caches and share dirs

Windows private cache: %TEMP%\\uw-tc ; WSL private cache: /var/tmp/uw-tc (disk, not tmpfs).
UW_HOSTSHARE (%TEMP%\\uw-share, /var/tmp/uw-share) is set in the host env of lci only: the fixture
env step then puts package stores / module caches there (shared by legs, saves downloads); on GitHub
it is unset and they go under runner.temp.
Seeded by copy (never links) from the shared cache: SEED_* lists below.
git runs with http.postBuffer=1 MiB (host global is 1000 MB, #571).
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

WIN_TC = os.path.join(tempfile.gettempdir(), 'uw-tc')
WIN_SHARE = os.path.join(tempfile.gettempdir(), 'uw-share')
WSL_TC = '/var/tmp/uw-tc'
WSL_SHARE = '/var/tmp/uw-share'
WIN_SHARED = os.path.join(os.environ['LOCALAPPDATA'], 'lci', 'toolcache')
SEED_WIN = [('node', '24.22.3')]
SEED_WSL = [('node', '24.23.0'), ('go', '1.23.12'), ('node', '12.22.12'), ('node', '16.20.2'), ('node', '18.20.8')]
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
os.environ.update(GITENV)


def wsl(cmd):
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', h.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)


def seed_win():
    for tool, v in SEED_WIN:
        dst = os.path.join(WIN_TC, tool, v)
        if not os.path.exists(dst):
            shutil.copytree(os.path.join(WIN_SHARED, tool, v), dst, symlinks=True)


def win(name):
    seed_win()
    os.makedirs(WIN_SHARE, exist_ok=True)
    os.environ['LCI_TOOL_CACHE'] = WIN_TC
    os.environ['UW_HOSTSHARE'] = WIN_SHARE
    try:
        h.win(name)
    finally:
        del os.environ['LCI_TOOL_CACHE']
        del os.environ['UW_HOSTSHARE']


def linux(name):
    m = h.meta(name)
    out = h.wsl_path(os.path.join(h.out_dir(name), 'linux.json'))
    script = h.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in h.cfg(name).get('lci_args', []))
    seed = ''.join(f'[ -d {WSL_TC}/{t}/{v} ] || {{ mkdir -p {WSL_TC}/{t}; cp -a "$HOME/.cache/lci/toolcache/{t}/{v}" {WSL_TC}/{t}/; }}; '
                   for t, v in SEED_WSL)
    gitenv = ' '.join(f'export {k}={v};' for k, v in GITENV.items())
    # WSL sets NAME to the host name; GitHub runners have no NAME (caarlos0/env tests read it).
    wsl(f'set -e; unset NAME; {seed}mkdir -p {WSL_SHARE}; export PATH={h.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; '
        f'export LCI_TOOL_CACHE={WSL_TC}; export UW_HOSTSHARE={WSL_SHARE}; {gitenv} '
        f"cd ~; python3 '{script}' '{h.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    print('linux', name, 'done (private tool cache)')


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'wipe':
        shutil.rmtree(WIN_TC, ignore_errors=True)
        shutil.rmtree(WIN_SHARE, ignore_errors=True)
        wsl(f'chmod -R u+w {WSL_SHARE} 2>/dev/null; rm -rf {WSL_TC} {WSL_SHARE}')
        return
    if cmd not in ('run', 'local', 'win', 'linux', 'gh'):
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
        if cmd in ('run', 'gh'):
            h.gh(n)
        h.compare(n)


if __name__ == '__main__':
    main()
