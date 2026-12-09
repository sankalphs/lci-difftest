#!/usr/bin/env python3
"""UO: rerun UA fixtures (findings/ua_tool.py + ua_local.py: one persistent clone, no --no-cache) with lci MAIN.

Usage (from D:\\Coding\\lci-difftest): python findings/uo_ua.py win|linux|cmp <fx>...
Uses the published shas in out/<fx>.<k>[label]/meta.json and GitHub results in out/<fx>.<k>/gh.json (no publish).
Writes out/uo-ua/<fx>.<k>[label]/{windows,linux}.json (+ report.md on cmp) and <side>.version.
"""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ua_tool as ua  # noqa: E402
import uo_tool as uo  # noqa: E402
dt = ua.dt


def odir(name):
    p = os.path.join(dt.ROOT, 'out', 'uo-ua', name)
    os.makedirs(p, exist_ok=True)
    for f in ('meta.json', 'gh.json'):
        src = os.path.join(dt.ROOT, 'out', name, f)
        if not os.path.exists(src):  # extra runs share the commit's GitHub result
            src = os.path.join(dt.ROOT, 'out', name.split('.')[0] + '.' + ''.join(ch for ch in name.split('.')[-1] if ch.isdigit()), f)
        shutil.copy(src, os.path.join(p, f))
    return p


def spec(fx, side):
    c = ua.ucfg(fx)
    runs = []
    for name, k, e in ua.plan(fx):
        m = json.load(open(os.path.join(odir(name), 'meta.json')))
        out = os.path.join(odir(name), side + '.json')
        if os.path.exists(out):
            os.remove(out)
        runs.append({'sha': m['sha'], 'out': dt.wsl_path(out) if side == 'linux' else out,
                     'env': (e or {}).get('env') or {}, 'args': (e or {}).get('args') or []})
    s = {'url': dt.URL, 'branch': 'fx/' + fx, 'runs': runs,
         'lci_args': c.get('lci_args', ['--parallel', '1']), 'wipe_tool_cache': True}
    if side == 'windows':
        s['work'] = os.path.join(uo.TEMP, 'uo-ua-work', fx)
        if c.get('private_tool_cache'):
            s['tool_cache'] = os.path.join(uo.WIN_STATE, 'tools-ua')
    else:
        s['work'] = '/var/tmp/uo-ua-work/' + fx
        if c.get('private_tool_cache'):
            s['tool_cache'] = '/var/tmp/uo-state/tools-ua'
    p = os.path.join(odir(fx + '.1'), 'ua-spec-' + side + '.json')
    json.dump(s, open(p, 'w', encoding='utf-8'), indent=1)
    return p


def win(fx):
    p = spec(fx, 'windows')
    env = dict(os.environ, **uo.GITENV)
    env['PATH'] = uo.WIN_BIN + os.pathsep + os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    env['LCI'] = os.path.join(uo.WIN_BIN, 'lci.exe')
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        env[k] = os.path.join(uo.WIN_STATE, sub)
        os.makedirs(env[k], exist_ok=True)
    uo.seed_win(env['LCI_TOOL_CACHE'])
    v = subprocess.run([env['LCI'], 'version'], capture_output=True, text=True).stdout.strip()
    open(os.path.join(odir(fx + '.1'), 'windows.version'), 'w').write(v + '\n')
    uo.mem_gate()
    subprocess.run([sys.executable, ua.LOCAL, p], check=True, env=env)
    print('win', fx, 'done', v[:50], flush=True)


def linux(fx):
    p = dt.wsl_path(spec(fx, 'linux'))
    src = dt.wsl_path(os.path.join(uo.WIN_BIN, 'lci-linux'))
    vout = dt.wsl_path(os.path.join(odir(fx + '.1'), 'linux.version'))
    S = '/var/tmp/uo-state'
    cmd = (f"[ -x /tmp/uo-bin/lci ] || {{ mkdir -p /tmp/uo-bin && cp '{src}' /tmp/uo-bin/lci && chmod +x /tmp/uo-bin/lci; }}; "
           f'export PATH=/tmp/uo-bin:{dt.LINUX_PATH}; export LCI=/tmp/uo-bin/lci; '
           f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions; '
           f'mkdir -p {S}/state {S}/tools {S}/actions /var/tmp/uo-ua-work; '
           'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; '
           f"cd /var/tmp; \"$LCI\" version > '{vout}'; python3 '{dt.wsl_path(ua.LOCAL)}' '{p}'")
    uo.mem_gate()
    subprocess.run(['wsl', '-d', dt.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', fx, 'done', flush=True)


def cmp(fx):
    for name, _k, _e in ua.plan(fx):
        old = uo.report_diffs(os.path.join(dt.ROOT, 'out', name, 'report.md'))
        new = uo.run_cmp('uo-ua', name) or {}
        for side in ('windows', 'linux'):
            n = new.get(side)
            if n is None:
                print(f'{name} {side}: main MISSING ({uo.lci_err("uo-ua", name, side)})')
                continue
            o = set(old.get(side, []))
            print(f'{name} {side}: err={uo.lci_err("uo-ua", name, side)} old={len(o)} main={len(n)} {"SAME" if o == set(n) else "CHANGED"}')
            for x in sorted(o - set(n)):
                print('   gone:', x[:300])
            for x in sorted(set(n) - o):
                print('   new: ', x[:300])


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    for n in names:
        {'win': win, 'linux': linux, 'cmp': cmp}[cmd](n)
