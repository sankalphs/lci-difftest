#!/usr/bin/env python3
"""TN: rerun VZ multi-commit fixtures (findings/vz_tool.py) with the lci MAIN build and private lci dirs.

Usage (from D:\\Coding\\lci-difftest): python findings/uo_vz.py win|linux|compare <fx>...
Reads out/<fx>/vz-meta.json (published commits, unchanged) and GitHub results out/<fx>@c<i>/gh.json.
Writes out/tn-vz/<fx>/vz-windows.json, vz-linux.json, vz-report.md, *.version.
Windows: %TEMP%/tn-bin/lci.exe, LCI_* under %TEMP%/tn-state, clones in %TEMP%/tn-vz.
WSL: /tmp/tn-bin/lci, LCI_* under /var/tmp/tn-state, clones in /var/tmp/tn-vz.
"""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vz_tool as vz  # noqa: E402
d = vz.d
import tn_tool as uo  # noqa: E402

_out_dir = d.out_dir


VB = os.environ.get('TN_VZ_BASE') == '1'


def uo_dir(name):
    p = os.path.join(d.ROOT, 'out', 'tn-vz' + ('-base' if VB else ''), name)
    os.makedirs(p, exist_ok=True)
    return p


def win(name):
    m = json.load(open(os.path.join(_out_dir(name), 'vz-meta.json')))
    c = vz.vzcfg(name)
    od = uo_dir(name)
    shutil.copy(os.path.join(_out_dir(name), 'vz-meta.json'), od)
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        os.environ[k] = os.path.join(uo.WIN_STATE + ('-base' if VB else ''), sub)
        os.makedirs(os.environ[k], exist_ok=True)
    uo.seed_win(os.environ['LCI_TOOL_CACHE'])
    os.environ.update(uo.GITENV)
    os.environ['VZ_WORK'] = os.path.join(uo.TEMP, 'tn-vz')
    os.environ['PATH'] = uo.WIN_BIN + os.pathsep + os.environ['PATH']
    lci = uo.BASE_WIN if VB else os.path.join(uo.WIN_BIN, 'lci.exe')
    v = subprocess.run([lci, 'version'], capture_output=True, text=True).stdout.strip()
    open(os.path.join(od, 'windows.version'), 'w').write(v + '\n')
    uo.mem_gate()
    vz.local(name, [x['sha'] for x in m['commits']], m['branch'], os.path.join(od, 'vz-windows.json'),
             c.get('lci_args', []), c.get('control', True), lci)


def linux(name):
    m = json.load(open(os.path.join(_out_dir(name), 'vz-meta.json')))
    od = uo_dir(name)
    shutil.copy(os.path.join(_out_dir(name), 'vz-meta.json'), od)
    out = d.wsl_path(os.path.join(od, 'vz-linux.json'))
    script = os.path.join(od, 'vz-linux.sh')
    args = json.dumps({'shas': [x['sha'] for x in m['commits']], 'branch': m['branch'], 'out': out,
                       'cfg': vz.vzcfg(name)})
    src = d.wsl_path(os.path.join(uo.WIN_BIN, 'lci-linux'))
    S = '/var/tmp/tn-state' + ('-base' if VB else '')
    B = '$HOME/.local/bin/lci' if VB else '/tmp/tn-bin/lci'
    with open(script, 'w', newline='\n') as f:
        f.write('#!/bin/bash\n')
        f.write(f"[ -x /tmp/tn-bin/lci ] || {{ mkdir -p /tmp/tn-bin && cp '{src}' /tmp/tn-bin/lci && chmod +x /tmp/tn-bin/lci; }}\n")
        f.write('export PATH="/tmp/tn-bin:%s"\n' % d.LINUX_PATH)
        f.write(f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions\n')
        f.write(f'mkdir -p {S}/state {S}/tools {S}/actions /var/tmp/tn-vz\n')
        f.write('export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576\n')
        f.write('export VZ_WORK=/var/tmp/tn-vz\ncd /var/tmp\n')
        f.write(B + " version > '%s'\n" % d.wsl_path(os.path.join(od, 'linux.version')))
        f.write(("TN_VZ_BASE=1 " if VB else "") + "python3 %s _linux %s '%s'\n" % (d.wsl_path(os.path.abspath(__file__)), name, args.replace("'", "'\\''")))
    uo.mem_gate()
    subprocess.run(['wsl', '-d', d.DISTRO, 'bash', d.wsl_path(script)], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def _linux(name, args):
    a = json.loads(args)
    c = a['cfg']
    vz.local(name, a['shas'], a['branch'], a['out'], c.get('lci_args', []), c.get('control', True), os.path.expanduser('~/.local/bin/lci') if VB else '/tmp/tn-bin/lci')


def compare(name):
    d.out_dir = lambda n: uo_dir(n) if n == name else _out_dir(n)
    try:
        vz.compare(name)
    finally:
        d.out_dir = _out_dir


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == '_linux':
        _linux(names[0], names[1])
        sys.exit(0)
    for n in names:
        {'win': win, 'linux': linux, 'compare': compare}[cmd](n)
