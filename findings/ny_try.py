#!/usr/bin/env python3
"""NY: run a fixture folder with lci before it is published. ny_try.py <fixture> [--wf a.yml] [lci args...]   (env DT_HOME, DIFFTEST_WORK, LCI, V=1 prints logs)"""
import json, os, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/harness')
import difftest as D, linux_host as L, local as M  # noqa: E402
fx, args = sys.argv[1], sys.argv[2:]
env = L.clean_env(); w = env['DIFFTEST_WORK'] + '/try-' + fx
assert os.path.realpath(w) == w and '/dt/ny/' in w
if os.path.exists(w):
    subprocess.run(['chmod', '-R', 'u+rwX', w]); shutil.rmtree(w)
shutil.copytree(ROOT + '/fixtures/' + fx, w)
g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, stdout=subprocess.DEVNULL)
g('init', '-q', '-b', 'fx/' + fx); g('add', '-A')
for f in D.cfg(fx).get('exec', []):
    g('update-index', '--chmod=+x', f); os.chmod(w + '/' + f, 0o755)
g('commit', '-qm', 'x'); g('remote', 'add', 'origin', D.URL)
p = subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--no-cache', *(args or ['--isolate', '--parallel', '3'])], cwd=w, env=env, capture_output=True, text=True, timeout=900)
try:
    e = json.loads(p.stdout); ld = e['result']['log_dir']; full = json.load(open(ld + '/result.json'))
except Exception:
    sys.exit('NO RESULT ' + p.stdout[-1500:] + p.stderr[-1500:])
print(fx, 'exit', p.returncode, 'gaps', [str(q)[:300] for q in full.get('gaps') or []], 'warn', e['result'].get('warnings'))
for job in full['jobs']:
    for leg in job.get('legs') or [job]:
        print('*', job['key'], leg.get('name'), leg.get('status'), leg.get('reason') or '', (leg.get('error') or '')[:300])
        for st in leg.get('steps') or []:
            t = open(ld + '/' + st['log'], errors='replace').read() if st.get('log') and os.path.isfile(ld + '/' + st['log']) else ''
            bad = (st.get('conclusion') or st.get('status')) not in ('success', 'skipped')
            if bad or os.environ.get('V'):
                print('   -', st.get('name'), st.get('conclusion') or st.get('status')); print('\n'.join('       ' + x[:220] for x in t.splitlines()[-25 if bad else -12:]))
            else:
                print('\n'.join('       ' + k + '=' + v for k, v in M.markers_from(t).items()) or '', end='\n' if M.markers_from(t) else '')
