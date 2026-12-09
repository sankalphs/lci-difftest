#!/usr/bin/env python3
"""tp: rerun recorded PR replays (#75-#77) with the main build, from pull refs.

Usage: python findings/tp_pr.py <fixture> <variant> win|wsl
variant: pr (win --pr n, wsl --event-file), headpr (win --pr n on the head branch).
Output: out/tp-main/<fixture>--<variant>/{windows,linux}.json, then compare.
"""
import json, os, shutil, subprocess, sys

ROOT = 'D:/Coding/lci-difftest'
sys.path.insert(0, ROOT + '/harness')
import difftest as D  # noqa: E402

TEMP = os.environ['TEMP']
WIN_BIN = os.path.join(TEMP, 'tp-bin')
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}

fx, variant, side = sys.argv[1:4]
st = json.load(open(f'{ROOT}/out/{fx}/pr_state.json'))
src = f'{ROOT}/out/{fx}--{variant}'
dst = f'{ROOT}/out/tp-main/{fx}--{variant}'
os.makedirs(dst, exist_ok=True)
for f in ('meta.json', 'gh.json', 'event.json'):
    if os.path.exists(os.path.join(src, f)):
        shutil.copy(os.path.join(src, f), os.path.join(dst, f))
script = ROOT + '/findings/tp_pr_local.py'
mode = 'pr' if variant in ('pr', 'headpr') else variant
if variant == 'headpr':
    mode = 'headpr'
args = [D.URL, st['head'], st['h2'], st['merge'], str(st['number'])]
if side == 'win':
    env = dict(os.environ, **GITENV)
    env['PATH'] = WIN_BIN + os.pathsep + os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    env['LCI'] = os.path.join(WIN_BIN, 'lci.exe')
    env['DIFFTEST_WORK'] = os.path.join(TEMP, 'tp-work')
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        env[k] = 'D:/tp-state/' + sub
    extra = []
    if len(sys.argv) > 4 and sys.argv[4] == 'ef':  # closed PR: --pr gives action closed; replay the recorded payload
        mode, extra = 'ef', [os.path.join(dst, 'event.json')]
    subprocess.run([sys.executable, script] + args + [os.path.join(dst, 'windows.json'), mode] + extra, env=env, timeout=1800)
else:
    S = '/var/tmp/tp-state'
    ev = D.wsl_path(os.path.join(dst, 'event.json'))
    q = ' '.join("'" + a + "'" for a in args)
    cmd = ('export PATH=/tmp/tp-bin:' + D.LINUX_PATH + '; export LCI=/tmp/tp-bin/lci; '
           f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions; '
           'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; '
           'export DIFFTEST_WORK=/var/tmp/tp-work; mkdir -p /var/tmp/tp-work; cd ~; '
           f"timeout 1800 python3 '{D.wsl_path(script)}' {q} '{D.wsl_path(os.path.join(dst, 'linux.json'))}' ef '{ev}'")
    subprocess.run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd],
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'), timeout=2000)
print('done', fx, variant, side, flush=True)
