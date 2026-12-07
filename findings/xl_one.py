"""XL: run one workflow file of a fixture with lci here and print the JSON summary + step errors.

  python3 findings/xl_one.py <fixture> <workflow-file>
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, wf = sys.argv[1], sys.argv[2]
d = tempfile.mkdtemp(prefix='xl1-')
shutil.copytree(os.path.join(ROOT, 'fixtures', name), d, dirs_exist_ok=True)
wd = os.path.join(d, '.github', 'workflows')
for g in os.listdir(wd):
    if g != wf:
        os.remove(os.path.join(wd, g))
git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
subprocess.run(git + ['add', '-A'], check=True)
subprocess.run(git + ['commit', '-qm', 'x'], check=True)
p = subprocess.run(['lci', 'run', '--json', '--no-cache'], cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
j = json.loads(p.stdout)
r = j.get('result') or {}
print('exit', p.returncode, 'ok', j.get('ok'), 'error', j.get('error'))
print('result keys', sorted(r))
for k in r:
    if k not in ('jobs', 'log_dir') and r[k]:
        print(' ', k, json.dumps(r[k])[:400])
full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
for jb in full.get('jobs', []):
    for lg in jb.get('legs') or []:
        for st in lg.get('steps') or []:
            print('  step', st.get('name'), st.get('status'), st.get('reason', ''), (st.get('error') or '')[:300])
shutil.rmtree(d, ignore_errors=True)
