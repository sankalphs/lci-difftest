#!/usr/bin/env python3
"""TS: up_tool (xk_tool per-file runs, --parallel 1) with the main build and private lci dirs; output under out/ts-main/<fx>/.

  python findings/ts_up.py local <fx> <side> [policy] [glob]   side e.g. tsmain (Windows) ; runs %TEMP%/ts-bin/lci.exe
  python findings/ts_up.py cmp <fx> <sides>                    writes out/ts-main/<fx>/xk-report.md
Private dirs: %TEMP%/ts-state/{state,actions}. xk-gh.json is copied from out/<fx>/.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TEMP = tempfile.gettempdir()
os.environ.setdefault('UP_LCI', os.path.join(TEMP, 'ts-bin', 'lci.exe'))
for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_ACTIONS_DIR', 'actions')):
    os.environ[k] = os.path.join(TEMP, 'ts-state', sub)
    os.makedirs(os.environ[k], exist_ok=True)
os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
import up_tool  # noqa: E402,F401  (patches xk_tool)
import xk_tool  # noqa: E402

ROOT = xk_tool.ROOT


def out(name):
    d = os.path.join(ROOT, 'out', 'ts-main', name)
    os.makedirs(d, exist_ok=True)
    src = os.path.join(ROOT, 'out', name)
    for f in os.listdir(src):
        if f in ('xk-gh.json', 'xk-windows.json', 'xk-linux.json', 'xk-winmain.json', 'meta.json') and not os.path.exists(os.path.join(d, f)):
            shutil.copy(os.path.join(src, f), os.path.join(d, f))
    return d


xk_tool.out = out
if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    {'local': xk_tool.local, 'cmp': xk_tool.cmp}[cmd](name, *sys.argv[3:])
