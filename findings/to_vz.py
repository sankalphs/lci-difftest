#!/usr/bin/env python3
"""TO: rerun VZ multi-commit fixtures (findings/vz_tool.py) with the lci MAIN build and private lci dirs.

Usage (from D:\\Coding\\lci-difftest): python findings/to_vz.py win|linux|compare <fx>...
Reads out/<fx>/vz-meta.json (published commits, unchanged) and GitHub results out/<fx>@c<i>/gh.json.
Writes out/to-vz/<fx>/vz-windows.json, vz-linux.json, vz-report.md, *.version.
Windows: %TEMP%/to-bin/lci.exe, LCI_* under %TEMP%/to-state, clones in %TEMP%/to-vz.
WSL: /tmp/to-bin/lci, LCI_* under /var/tmp/to-state, clones in /var/tmp/to-vz.
"""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vz_tool as vz  # noqa: E402
d = vz.d
import to_tool as uo  # noqa: E402

_out_dir = d.out_dir


def to_dir(name):
    p = os.path.join(d.ROOT, 'out', 'to-vz', name)
    os.makedirs(p, exist_ok=True)
    return p


def win(name):
    m = json.load(open(os.path.join(_out_dir(name), 'vz-meta.json')))
    c = vz.vzcfg(name)
    od = to_dir(name)
    shutil.copy(os.path.join(_out_dir(name), 'vz-meta.json'), od)
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        os.environ[k] = os.path.join(uo.WIN_STATE, sub)
        os.makedirs(os.environ[k], exist_ok=True)
    uo.seed_win(os.environ['LCI_TOOL_CACHE'])
    os.environ.update(uo.GITENV)
    os.environ['VZ_WORK'] = os.path.join(uo.SCR, 'to-vz')
    os.environ['PATH'] = uo.WIN_BIN + os.pathsep + os.environ['PATH']
    lci = os.path.join(uo.WIN_BIN, 'lci.exe')
    v = subprocess.run([lci, 'version'], capture_output=True, text=True).stdout.strip()
    open(os.path.join(od, 'windows.version'), 'w').write(v + '\n')
    uo.mem_gate()
    vz.local(name, [x['sha'] for x in m['commits']], m['branch'], os.path.join(od, 'vz-windows.json'),
             c.get('lci_args', []), c.get('control', True), lci)


def linux(name):
    m = json.load(open(os.path.join(_out_dir(name), 'vz-meta.json')))
    od = to_dir(name)
    shutil.copy(os.path.join(_out_dir(name), 'vz-meta.json'), od)
    out = d.wsl_path(os.path.join(od, 'vz-linux.json'))
    script = os.path.join(od, 'vz-linux.sh')
    args = json.dumps({'shas': [x['sha'] for x in m['commits']], 'branch': m['branch'], 'out': out,
                       'cfg': vz.vzcfg(name)})
    src = d.wsl_path(os.path.join(uo.WIN_BIN, 'lci-linux'))
    S = '/var/tmp/to-state'
    with open(script, 'w', newline='\n') as f:
        f.write('#!/bin/bash\n')
        f.write(f"[ -x /tmp/to-bin/lci ] || {{ mkdir -p /tmp/to-bin && cp '{src}' /tmp/to-bin/lci && chmod +x /tmp/to-bin/lci; }}\n")
        f.write('export PATH="/tmp/to-bin:%s"\n' % d.LINUX_PATH)
        f.write(f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions\n')
        f.write(f'mkdir -p {S}/state {S}/tools {S}/actions /var/tmp/to-vz\n')
        f.write('export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576\n')
        f.write('export VZ_WORK=/var/tmp/to-vz\ncd /var/tmp\n')
        f.write("/tmp/to-bin/lci version > '%s'\n" % d.wsl_path(os.path.join(od, 'linux.version')))
        f.write("python3 %s _linux %s '%s'\n" % (d.wsl_path(os.path.abspath(__file__)), name, args.replace("'", "'\\''")))
    uo.mem_gate()
    subprocess.run(['wsl', '-d', d.DISTRO, 'bash', d.wsl_path(script)], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def _linux(name, args):
    a = json.loads(args)
    c = a['cfg']
    vz.local(name, a['shas'], a['branch'], a['out'], c.get('lci_args', []), c.get('control', True), '/tmp/to-bin/lci')


def compare(name):
    d.out_dir = lambda n: to_dir(n) if n == name else _out_dir(n)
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
