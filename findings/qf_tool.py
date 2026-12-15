"""QF: us_tool (per-file lci runs, --parallel 1) with a free-memory check before each lci run,
the 1 MiB http.postBuffer for git, and temp dirs under %TEMP%/qf-scratch.

  python findings/qf_tool.py local <fx> windows [policy] [glob]
  python findings/qf_tool.py wsl <fx> [policy] [glob]
  python findings/qf_tool.py gh <fx>
  python findings/qf_tool.py cmp <fx>
"""
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import us_tool  # noqa: E402
import xk_tool  # noqa: E402

os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
_inner = xk_tool.subprocess.run


def free_mb():
    if os.name != 'nt':
        for line in open('/proc/meminfo'):
            if line.startswith('MemAvailable:'):
                return int(line.split()[1]) // 1024
        return 99999
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True)
    try:
        return int(p.stdout.strip())
    except ValueError:
        return 99999


def _guarded(args, *a, **kw):
    if isinstance(args, list) and args[:2] == ['lci', 'run']:
        while (m := free_mb()) < 1500:
            print(f'NOTE: free commit memory {m} MB < 1500, waiting 30 s', flush=True)
            time.sleep(30)
    return _inner(args, *a, **kw)


xk_tool.subprocess.run = _guarded
_scratch = os.path.join(tempfile.gettempdir(), 'qf-scratch')
os.makedirs(_scratch, exist_ok=True)
_mk = tempfile.mkdtemp
xk_tool.tempfile.mkdtemp = lambda prefix='xk-', **kw: _mk(prefix='xk-qf-', dir=_scratch)


def wsl(name, policy='all', pat='*'):
    script = '/mnt/d/Coding/lci-difftest/findings/qf_tool.py'
    cmd = f"export PATH={xk_tool.LINUX_PATH}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}' '{pat}'"
    us_tool._run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                 env=dict(os.environ, MSYS_NO_PATHCONV='1'))


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'wsl':
        wsl(*args)
    else:
        getattr(xk_tool, cmd)(*args)
