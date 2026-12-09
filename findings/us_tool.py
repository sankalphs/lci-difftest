"""US: xk_tool with one lci run at a time and --parallel 1 (host memory is tight).

  python findings/us_tool.py local <fx> windows [policy] [glob]
  python findings/us_tool.py wsl <fx> [policy] [glob]
  python findings/us_tool.py gh <fx>
  python findings/us_tool.py cmp <fx>
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xk_tool  # noqa: E402

_run = subprocess.run


def _one(args, *a, **kw):
    if isinstance(args, list) and args[:2] == ['lci', 'run']:
        args = list(args)
        i = args.index('--parallel')
        args[i + 1] = '1'
    return _run(args, *a, **kw)


class _Serial(xk_tool.cf.ThreadPoolExecutor):
    def __init__(self, *_a, **_kw):
        super().__init__(1)


_rmtree = xk_tool.shutil.rmtree


def _rm(path, ignore_errors=False):
    """git object files are read-only on Windows: clear the bit and retry."""
    def onexc(func, p, _e):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass
    _rmtree(path, onerror=onexc)


xk_tool.subprocess.run = _one
xk_tool.cf.ThreadPoolExecutor = _Serial
xk_tool.shutil.rmtree = _rm


def wsl(name, policy='all', pat='*'):
    script = '/mnt/d/Coding/lci-difftest/findings/us_tool.py'
    cmd = f"export PATH={xk_tool.LINUX_PATH}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}' '{pat}'"
    _run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
         env=dict(os.environ, MSYS_NO_PATHCONV='1'))


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'wsl':
        wsl(*args)
    else:
        getattr(xk_tool, cmd)(*args)
