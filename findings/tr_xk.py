#!/usr/bin/env python3
"""TR: run xk_tool job-graph fixtures with the lci MAIN build into out/tr-main/<fx>/ (not the old out/<fx>/).

  python findings/tr_xk.py local <fx> windows [policy] [glob]   (Windows host, %TEMP%/tr-bin/lci.exe)
  python3 findings/tr_xk.py local <fx> linux [policy] [glob]    (inside WSL, /tmp/tr-bin/lci)
  python findings/tr_xk.py wsl <fx> [policy] [glob]              (starts the linux form in WSL)
  python findings/tr_xk.py cmp <fx>
Env TR_PARALLEL (default 1) replaces xk_tool's --parallel 4; one case file at a time.
Private LCI_STATE_DIR / LCI_ACTIONS_DIR / LCI_TOOL_CACHE: %TEMP%/tr-state, /var/tmp/tr-state.
"""
import concurrent.futures as _cf, os, shutil, subprocess as _sp, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import importlib
MOD = os.environ.get('TR_MOD', 'xk_tool')  # also xl_tool (same layout)
xk_tool = importlib.import_module(MOD)

WSL = sys.platform != 'win32'
TEMP = os.environ.get('TEMP') or '/tmp'
PAR = os.environ.get('TR_PARALLEL', '1')
if WSL:
    BIN, STATE = '/tmp/tr-bin', '/var/tmp/tr-state'
else:
    BIN, STATE = os.path.join(TEMP, 'tr-bin'), os.path.join(TEMP, 'tr-state')
os.environ['PATH'] = BIN + os.pathsep + os.environ['PATH']
for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
    os.environ[k] = os.path.join(STATE, sub)
    os.makedirs(os.environ[k], exist_ok=True)


def out(name):
    d = os.path.join(ROOT, 'out', 'tr-main', name)
    os.makedirs(d, exist_ok=True)
    for f in ('xk-gh.json', 'xl-gh.json', 'meta.json'):
        s = os.path.join(ROOT, 'out', name, f)
        if os.path.exists(s) and not os.path.exists(os.path.join(d, f)):
            shutil.copy(s, os.path.join(d, f))
    return d


def _run(args, *a, **kw):
    if args and args[0] == 'lci':
        args = list(args)
        if '--parallel' in args:
            i = args.index('--parallel')
            args[i + 1] = PAR
        args[0] = os.path.join(BIN, 'lci.exe' if not WSL else 'lci')
    return _sp.run(args, *a, **kw)


xk_tool.subprocess = types.SimpleNamespace(run=_run, PIPE=_sp.PIPE)
xk_tool.cf = types.SimpleNamespace(ThreadPoolExecutor=lambda n: _cf.ThreadPoolExecutor(1))
xk_tool.out = out


def wsl(name, policy='all', *pat):
    src = '/mnt/c' + TEMP[2:].replace('\\', '/') + '/tr-bin/lci-linux'
    script = '/mnt/d/Coding/lci-difftest/findings/tr_xk.py'
    cmd = (f"[ -x /tmp/tr-bin/lci ] || {{ mkdir -p /tmp/tr-bin && cp '{src}' /tmp/tr-bin/lci && chmod +x /tmp/tr-bin/lci; }}; "
           f"export PATH={xk_tool.LINUX_PATH} TR_PARALLEL={PAR} TR_MOD={MOD}; cd /tmp; python3 '{script}' local '{name}' linux '{policy}' " + ' '.join("'" + x + "'" for x in pat))
    _sp.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
            env=dict(os.environ, MSYS_NO_PATHCONV='1'))


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    rest = sys.argv[3:]
    {'local': xk_tool.local, 'wsl': wsl, 'cmp': xk_tool.cmp}[cmd](name, *rest)
