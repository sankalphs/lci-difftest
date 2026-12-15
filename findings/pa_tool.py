#!/usr/bin/env python3
"""PA: run findings/xm_tool.py steps one after the other (one lci process at a time).

  python findings/pa_tool.py all <fixture>...   pub all, then per fixture: win, wsl, gh, cmp
  python findings/pa_tool.py <step> <fixture>... any xm_tool step (pub, gh, win, wsl, cmp, clean)
Set PYTHONUTF8=1 PYTHONIOENCODING=utf-8.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
import xm_tool as x  # noqa: E402


def free_mb():
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True)
    try:
        return int(p.stdout.strip())
    except ValueError:
        return -1


def guarded(f, n):
    import time
    for _ in range(60):
        m = free_mb()
        if m < 0 or m >= 1500:
            break
        print(f'free commit memory {m} MB < 1500: waiting', flush=True)
        time.sleep(30)
    f(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        for n in names:
            x.pub(n)
        for n in names:
            guarded(x.win, n)
            guarded(x.wsl, n)
        for n in names:
            x.gh(n)
            x.cmp(n)
    else:
        for n in names:
            fn = {'pub': x.pub, 'gh': x.gh, 'win': x.win, 'wsl': x.wsl, 'cmp': x.cmp, 'clean': x.clean, 'build': x.build}[cmd]
            guarded(fn, n) if cmd in ('win', 'wsl') else fn(n)
