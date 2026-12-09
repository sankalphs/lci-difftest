#!/usr/bin/env python3
"""TR: re-run the XM on: filter fixtures (lci plan per ref) with the lci MAIN build; compare with the recorded GitHub runs.

  python findings/tr_xm.py win <fx>...    -> out/tr-main/<fx>/xm-windows.json  (%TEMP%/tr-bin/lci.exe)
  python findings/tr_xm.py wsl <fx>...    -> out/tr-main/<fx>/xm-linux.json    (/tmp/tr-bin/lci)
  python findings/tr_xm.py cmp <fx>...    -> out/tr-main/<fx>/xm-report.md
Uses the local build repo out/<fx>/build (the GitHub refs are deleted) and its xm-meta.json / xm-gh.json.
"""
import os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import xm_tool  # noqa: E402

TEMP = os.environ['TEMP']
BIN = os.path.join(TEMP, 'tr-bin')
STATE = os.path.join(TEMP, 'tr-state')


def od(name):
    d = os.path.join(ROOT, 'out', 'tr-main', name)
    os.makedirs(d, exist_ok=True)
    for f in ('xm-meta.json', 'xm-gh.json'):
        if not os.path.exists(os.path.join(d, f)):
            shutil.copy(os.path.join(ROOT, 'out', name, f), os.path.join(d, f))
    return d


xm_tool.od = od


def win(name):
    o = od(name)
    env = dict(os.environ)
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        env[k] = os.path.join(STATE, sub)
        os.makedirs(env[k], exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'xm_plan.py'), os.path.join(ROOT, 'out', name, 'build'),
                    os.path.join(o, 'xm-meta.json'), os.path.join(o, 'xm-windows.json'),
                    os.path.join(TEMP, 'tr-xm', name), os.path.join(BIN, 'lci.exe')], check=True, env=env)


def wsl(name):
    o = od(name)
    wp = xm_tool.d.wsl_path
    src = wp(os.path.join(BIN, 'lci-linux'))
    cmd = (f"[ -x /tmp/tr-bin/lci ] || {{ mkdir -p /tmp/tr-bin && cp '{src}' /tmp/tr-bin/lci && chmod +x /tmp/tr-bin/lci; }}; "
           f'export PATH={xm_tool.d.LINUX_PATH}; S=/var/tmp/tr-state; '
           'export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions; '
           'mkdir -p $LCI_STATE_DIR $LCI_TOOL_CACHE $LCI_ACTIONS_DIR /tmp/tr-xm; '
           f"python3 '{wp(os.path.join(HERE, 'xm_plan.py'))}' '{wp(os.path.join(ROOT, 'out', name, 'build'))}' "
           f"'{wp(os.path.join(o, 'xm-meta.json'))}' '{wp(os.path.join(o, 'xm-linux.json'))}' /tmp/tr-xm/{name} /tmp/tr-bin/lci")
    subprocess.run(['wsl', '-d', xm_tool.d.DISTRO, '--cd', '/tmp', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


if __name__ == '__main__':
    cmd = sys.argv[1]
    for n in sys.argv[2:]:
        {'win': win, 'wsl': wsl, 'cmp': xm_tool.cmp}[cmd](n)
