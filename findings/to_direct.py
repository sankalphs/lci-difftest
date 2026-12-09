#!/usr/bin/env python3
"""TO: clone fx/<fixture> (as an unpushed branch, like harness/local.py) and run the main lci build directly,
keeping the whole `lci <cmd> --json` output (warnings, gaps, failures) that the harness result drops.

Usage (Windows python or WSL python3, from anywhere):
  to_direct.py <fixture> <out.json> [lci args...]       default args: run --json --parallel 1
The caller sets LCI (binary), LCI_STATE_DIR, LCI_ACTIONS_DIR, LCI_TOOL_CACHE (Windows: this script sets the private
D:/to-scratch ones when they are unset). Clone dir: TO_WORK (default D:/to-scratch/direct or /var/tmp/to-direct).
"""
import json, os, shutil, subprocess, sys

fx, out = sys.argv[1], sys.argv[2]
args = sys.argv[3:] or ['run', '--json', '--parallel', '1']
win = os.name == 'nt'
if win:
    base = r'D:\to-scratch\to-state'
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        os.environ.setdefault(k, os.path.join(base, sub))
    os.environ.setdefault('LCI', os.path.join(os.environ['TEMP'], 'to-bin', 'lci.exe'))
work = os.environ.get('TO_WORK') or (r'D:\to-scratch\direct' if win else '/var/tmp/to-direct')
os.makedirs(work, exist_ok=True)
d = os.path.join(work, fx)
shutil.rmtree(d, ignore_errors=True)
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
subprocess.run(['git', 'clone', '-q', '--branch', 'fx/' + fx, '--single-branch',
                'https://github.com/sankalphs/lci-difftest.git', d], check=True, env=env)
subprocess.run(['git', '-C', d, 'branch', '--unset-upstream'], env=env, capture_output=True)
subprocess.run(['git', '-C', d, 'update-ref', '-d', 'refs/remotes/origin/fx/' + fx], env=env)
p = subprocess.run([os.environ['LCI']] + args, cwd=d, capture_output=True, text=True, encoding='utf-8',
                   errors='replace', env=env, timeout=1800)
try:
    res = json.loads(p.stdout)
except ValueError:
    res = {'raw': p.stdout[-4000:]}
res['_exit'] = p.returncode
res['_stderr'] = p.stderr[-2000:]
res['_work'] = d
json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
print('direct', fx, 'exit', p.returncode, 'ok', res.get('ok'), 'code', (res.get('error') or {}).get('code'))
