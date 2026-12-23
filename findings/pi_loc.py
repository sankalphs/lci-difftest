#!/usr/bin/env python3
"""Local lci run of one fixture without a push. Usage: pi_loc.py <fixture> [lci] ; prints DIFF lines per job and the errors."""
import json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/harness')
import linux_host as L
fx, lci = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'lci')
env = L.clean_env()
d = os.path.join(env['DIFFTEST_WORK'], 'loc-' + fx)
shutil.rmtree(d, ignore_errors=True)
shutil.copytree(ROOT + '/fixtures/' + fx, d)
g = lambda *a: subprocess.run(['git', '-C', d, *a], env=env, check=True, capture_output=True)
g('init', '-q', '-b', 'fx/' + fx); g('add', '-A'); g('commit', '-qm', 'fixture ' + fx)
g('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
p = subprocess.run([lci, 'run', '--json', '--os-policy', 'strict', '--no-cache'], cwd=d, env=env, capture_output=True, text=True)
r = json.loads(p.stdout)
print('exit', p.returncode, json.dumps(r.get('error'))[:1500], json.dumps((r.get('result') or {}).get('invalid_workflows'))[:3000])
ld = (r.get('result') or {}).get('log_dir')
print(ld)
if ld:
    R = json.load(open(ld + '/result.json'))
    for j in R['jobs']:
        for l in j.get('legs') or []:
            bad = [(s.get('name', '')[:40], s.get('error') or s.get('message')) for s in l.get('steps') or [] if s.get('outcome') == 'failure']
            print(j['id'], '|', l.get('name'), l.get('status'), l.get('reason', ''), str(l.get('error', ''))[:300], str(bad)[:600])
        if not j.get('legs'): print(j['id'], j.get('status'), j.get('reason'), j.get('note', ''))
