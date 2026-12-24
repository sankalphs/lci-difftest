#!/usr/bin/env python3
"""lci on a published mo fixture in a single-branch clone: mo_local.py <fixture> <tag> [lci run args...]
Writes out/<fixture>/<tag>.json (same form as linux.json, plus step logs). Env: DT_HOME, DIFFTEST_WORK, TMPDIR, LCI. KEEP=1 uses the clone again."""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import difftest as D, linux_host as H, local as L  # noqa: E402

fx, tag, args = sys.argv[1], sys.argv[2], sys.argv[3:]
m = D.meta(fx)
base = os.environ['DIFFTEST_WORK']
env = H.clean_env()
env['TMPDIR'] = os.environ['TMPDIR']
if not env['HOME'].startswith(os.environ.get('DIFFTEST_SCRATCH', '/tmp/')) or '/dt/mo/' not in env['HOME'] + '/':
    sys.exit('set DT_HOME')
env['JAVA_TOOL_OPTIONS'] = env.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + env['HOME']
for k in ('NPM_CONFIG_USERCONFIG', 'NODE_PATH', 'JAVA_HOME', 'XDG_CACHE_HOME', 'XDG_DATA_HOME', 'UV_CACHE_DIR', 'PIP_CACHE_DIR', 'GOPATH', 'GOBIN', 'GOCACHE', 'GOMODCACHE'):
    env.pop(k, None)
env['GRADLE_USER_HOME'] = env['HOME'] + '/.gradle'
w = os.path.join(base, 's-' + fx)
if not os.environ.get('KEEP') or not os.path.isdir(w):
    subprocess.run(['rm', '-rf', '--', w], check=True)
    subprocess.run(['git', 'clone', '-q', '--single-branch', '--no-tags', '-b', m['branch'], D.URL, w], check=True, env=env)
    subprocess.run(['git', '-C', w, 'branch', '--unset-upstream'], check=True, env=env)
    subprocess.run(['git', '-C', w, 'update-ref', '-d', 'refs/remotes/origin/' + m['branch']], check=True, env=env)
t0 = time.time()
p = subprocess.run([os.environ.get('LCI', os.path.expanduser('~/.local/bin/lci')), 'run', '--json', '--os-policy', 'strict'] + args, cwd=w, env=env,
                   capture_output=True, text=True, errors='replace', timeout=1500)
r = {'cmd': args, 'exit': p.returncode, 'seconds': round(time.time() - t0, 1), 'jobs': {}}
try:
    e = json.loads(p.stdout)
except ValueError:
    sys.exit('bad json ' + p.stdout[-1000:] + p.stderr[-2000:])
r['error'] = e.get('error')
res = e.get('result') or {}
ld = res.get('log_dir') or ''
full = json.load(open(os.path.join(ld, 'result.json'))) if ld and os.path.exists(os.path.join(ld, 'result.json')) else res
r['gaps'], r['annotations'], r['shimmed'] = full.get('gaps'), full.get('annotations'), full.get('shimmed')
r['log_dir'] = ld
for j in full.get('jobs', []):
    for leg in j.get('legs') or [{'name': j.get('name') or j['id'], 'status': j.get('status'), 'reason': j.get('reason')}]:
        steps, marks = [], {}
        for s in leg.get('steps') or []:
            lp = os.path.join(ld, s.get('log') or '')
            text = open(lp, encoding='utf-8', errors='replace').read() if s.get('log') and os.path.isfile(lp) else ''
            marks.update(L.markers_from(text))
            steps.append({'name': s.get('name'), 'conclusion': s.get('conclusion'), 'outcome': s.get('outcome'), 'reason': s.get('reason', ''),
                          'error': s.get('error', ''), 'log': '' if (s.get('name') or '').startswith('p ') else text[-6000:]})
        r['jobs'][j['key'].split('/')[0] + '/' + leg.get('name', j['id'])] = {'conclusion': leg.get('status'), 'reason': leg.get('reason', ''),
                                                                              'error': leg.get('error', ''), 'steps': steps, 'markers': marks}
json.dump(r, open(os.path.join(D.out_dir(fx), tag + '.json'), 'w'), indent=1)
print(fx, tag, 'exit', r['exit'], r['seconds'], 's jobs', len(r['jobs']), 'err', json.dumps(r['error'])[:300])
