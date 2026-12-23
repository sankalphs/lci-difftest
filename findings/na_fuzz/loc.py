"""Local lci run of a fixture without a push; prints counts and errors, and writes linux-like markers to $NA/<fx>.json. loc.py <fx> [lci]"""
import json, os, re, shutil, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT + '/harness')
import linux_host as L
fx, lci = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'lci'); env = L.clean_env()
d = os.path.join(env['DIFFTEST_WORK'], 'loc-' + fx); shutil.rmtree(d, ignore_errors=True); shutil.copytree(ROOT + '/fixtures/' + fx, d)
g = lambda *a: subprocess.run(['git', '-C', d, *a], env=env, check=True, capture_output=True)
g('init', '-q', '-b', 'fx/' + fx); g('add', '-A'); g('commit', '-qm', 'fixture ' + fx); g('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git')
t = time.time(); p = subprocess.run([lci, 'run', '--json', '--os-policy', 'strict', '--no-cache'], cwd=d, env=env, capture_output=True, text=True, timeout=600)
try: r = json.loads(p.stdout)
except Exception: print(p.returncode, p.stdout[-1500:], p.stderr[-1500:]); sys.exit(1)
print('exit', p.returncode, '%.1fs' % (time.time() - t), json.dumps(r.get('error'))[:1500], json.dumps((r.get('result') or {}).get('invalid_workflows'))[:2500])
ld = (r.get('result') or {}).get('log_dir'); M = {}
if ld:
    R = json.load(open(ld + '/result.json'))
    for j in R['jobs']:
        for l in j.get('legs') or [j]:
            bad = [(s.get('name', '')[:40], (s.get('error') or s.get('message') or '')[:300]) for s in l.get('steps') or [] if s.get('outcome') == 'failure']
            print(j['id'], '|', l.get('name'), l.get('status'), l.get('reason', ''), str(l.get('error', ''))[:300], str(bad[:4])[:900])
    for dp, _, fs in os.walk(ld):
        for f in fs:
            for line in open(os.path.join(dp, f), encoding='utf-8', errors='replace'):
                m = re.search(r'DIFF::([A-Za-z0-9_.\-]+)=(.*)$', line.rstrip('\n'))
                if m and not line.lstrip().startswith(('{', '"')): M[m.group(1)] = m.group(2)
print('markers', len(M), ld); json.dump(M, open(os.environ['NA'] + '/' + fx + '.json', 'w'))
