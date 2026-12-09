#!/usr/bin/env python3
"""UF helper: run a fixture with lci on a PRIVATE tool cache (LCI_TOOL_CACHE) on both hosts.

usage: python findings/uf_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/uf_tool.py local <fx>...   win+linux only (fixture already published), then compare
       python findings/uf_tool.py win <fx>...     windows only (+ compare)
       python findings/uf_tool.py linux <fx>...   linux only (+ compare)
       python findings/uf_tool.py wipe            delete both private caches

Windows private cache: %TEMP%\\uf-tc ; WSL private cache: /tmp/uf-tc (tmpfs; seeded in the same wsl call).
Node 24 (runtime) and 20.18.0 entries are copied (read-only) from the shared cache.
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

GITCFG = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
os.environ.update(GITCFG)

WIN_TC = os.path.join(tempfile.gettempdir(), 'uf-tc')
WSL_TC = '/tmp/uf-tc'
WIN_SHARED = os.path.join(os.environ['LOCALAPPDATA'], 'lci', 'toolcache')
SEED_WIN = ['24.22.3', '20.18.0']
SEED_WSL = ['24.23.0', '20.18.0']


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
        f'export LCI_TOOL_CACHE={WSL_TC}; export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; '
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
        if cmd == 'run':
            h.gh(n)
        h.compare(n)


if __name__ == '__main__':
    main()
