#!/usr/bin/env python3
"""VM helper: run a fixture with lci on a PRIVATE tool cache (LCI_TOOL_CACHE) on both hosts.

usage: python findings/vm_tool.py seed            copy lci's node runtime entries into the private caches
       python findings/vm_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/vm_tool.py local <fx>...   win+linux on the private caches only (fixture already published)
       python findings/vm_tool.py wipe            delete both private caches

Windows private cache: %TEMP%\\vm-tc ; WSL private cache: ~/vm-tc (native fs).
The shared lci tool caches are never written: every lci call here sets LCI_TOOL_CACHE.
"""
import os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

WIN_TC = os.path.join(tempfile.gettempdir(), 'vm-tc')
WSL_TC = '$HOME/vm-tc'
WIN_SHARED = os.path.join(os.environ['LOCALAPPDATA'], 'lci', 'toolcache')
SEED_WIN = ['24.22.3', '22.23.5', '20.20.2']
SEED_WSL = ['24.23.0', '22.23.5', '20.20.2']


def wsl(cmd):
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', h.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)


def seed():
    import shutil
    for v in SEED_WIN:
        dst = os.path.join(WIN_TC, 'node', v)
        if not os.path.exists(dst):
            shutil.copytree(os.path.join(WIN_SHARED, 'node', v), dst, symlinks=True)
    if 'julia' in sys.argv[2:]:
        dst = os.path.join(WIN_TC, 'julia', '1.11.7')
        if not os.path.exists(dst):
            shutil.copytree(os.path.join(WIN_SHARED, 'julia', '1.11.7'), dst, symlinks=True)
    vs = ' '.join(SEED_WSL)
    jl = ''
    if 'julia' in sys.argv[2:]:
        jl = (f'; mkdir -p {WSL_TC}/julia; [ -d {WSL_TC}/julia/1.11.7 ] || '
              f'cp -a "$HOME/.cache/lci/toolcache/julia/1.11.7" {WSL_TC}/julia/; ls -a {WSL_TC}/julia/1.11.7')
    wsl(f'set -e; mkdir -p {WSL_TC}/node; for v in {vs}; do [ -d {WSL_TC}/node/$v ] || '
        f'cp -a "$HOME/.cache/lci/toolcache/node/$v" {WSL_TC}/node/; done; ls {WSL_TC}/node' + jl)
    print('seeded', WIN_TC, WSL_TC)


def local(name):
    os.environ['LCI_TOOL_CACHE'] = WIN_TC
    try:
        h.win(name)
    finally:
        del os.environ['LCI_TOOL_CACHE']
    m = h.meta(name)
    out = h.wsl_path(os.path.join(h.out_dir(name), 'linux.json'))
    script = h.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in h.cfg(name).get('lci_args', []))
    wsl(f'export PATH={h.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export LCI_TOOL_CACHE={WSL_TC}; '
        f"cd ~; python3 '{script}' '{h.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    print('linux', name, 'done (private tool cache)')


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if os.environ.get('VM_ARGS'):  # JSON list: replaces difftest.json lci_args (e.g. ["--parallel", "2"])
        import json
        orig = h.cfg
        h.cfg = lambda n: dict(orig(n), lci_args=json.loads(os.environ['VM_ARGS']))
    if cmd == 'seed':
        seed()
    elif cmd == 'wipe':
        import shutil
        shutil.rmtree(WIN_TC, ignore_errors=True)
        wsl(f'rm -rf {WSL_TC}')
    elif cmd in ('run', 'local'):
        for n in names:
            if cmd == 'run':
                h.publish(n)
            local(n)
            if cmd == 'run':
                h.gh(n)
            h.compare(n)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
