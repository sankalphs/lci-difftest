#!/usr/bin/env python3
"""UP: xk_tool with one lci run at a time and --parallel 1 (memory is tight).

  python findings/up_tool.py local <fx> windows [policy] [glob]
  python findings/up_tool.py wsl <fx> [policy] [glob]
  python findings/up_tool.py gh <fx>
  python findings/up_tool.py cmp <fx> [sides]
UP_LCI=<path> runs that lci binary (use side name winmain).
"""
import concurrent.futures as _cf
import os, subprocess, sys, types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xk_tool  # noqa: E402

_run = subprocess.run


def _patched_run(args, *a, **kw):
    if isinstance(args, list) and args[:2] == ['lci', 'run']:
        args = list(args)
        i = args.index('--parallel')
        args[i + 1] = '1'
        if os.environ.get('UP_LCI'):
            args[0] = os.environ['UP_LCI']  # e.g. a local build of main
    return _run(args, *a, **kw)


xk_tool.subprocess = types.SimpleNamespace(run=_patched_run, PIPE=subprocess.PIPE)
xk_tool.cf = types.SimpleNamespace(ThreadPoolExecutor=lambda n: _cf.ThreadPoolExecutor(1))


def wsl(name, policy='all', pat='*'):
    script = '/mnt/d/Coding/lci-difftest/findings/up_tool.py'
    cmd = f"export PATH={xk_tool.LINUX_PATH}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}' '{pat}'"
    _run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
         env=dict(os.environ, MSYS_NO_PATHCONV='1'))


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    {'local': xk_tool.local, 'wsl': wsl, 'gh': xk_tool.gh, 'cmp': xk_tool.cmp}[cmd](name, *rest)
