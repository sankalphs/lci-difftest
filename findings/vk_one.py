"""VK: run chosen case files of a fixture with lci in one temp repo and print each leg/step error and markers.

  python findings/vk_one.py <fixture> <substring>...      (Windows host, --os-policy all)
  python3 findings/vk_one.py <fixture> <substring>...     (WSL)
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
fx, pats = sys.argv[1], sys.argv[2:]
d = tempfile.mkdtemp(prefix='vk-')
try:
    shutil.copytree(os.path.join(ROOT, 'fixtures', fx), d, dirs_exist_ok=True)
    wd = os.path.join(d, '.github', 'workflows')
    for f in os.listdir(wd):
        if not any(p in f for p in pats):
            os.remove(os.path.join(wd, f))
    g = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
    subprocess.run(g + ['init', '-q', '-b', 'fx/vk-one'], check=True)
    subprocess.run(g + ['add', '-A'], check=True)
    subprocess.run(g + ['commit', '-qm', 'x'], check=True)
    p = subprocess.run([os.environ.get('LCI_BIN', 'lci'), 'run', '--json', '--no-cache', '--os-policy', 'all', '--parallel', '1'], cwd=d,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    j = json.loads(p.stdout)
    print('exit', p.returncode, (j.get('error') or {}).get('message', '')[:400])
    r = j.get('result') or {}
    full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8')) if r.get('log_dir') else {}
    for jb in full.get('jobs', []):
        for lg in jb.get('legs') or []:
            print('JOB', jb.get('id'), lg.get('name'), lg.get('status'), (lg.get('error') or '')[:300])
            for st in lg.get('steps') or []:
                lp = os.path.join(r['log_dir'], st.get('log') or '')
                mk = ''
                if st.get('log') and os.path.isfile(lp):
                    mk = ' '.join(l.split('DIFF::', 1)[1].strip() for l in open(lp, encoding='utf-8', errors='replace')
                                  if 'DIFF::' in l)
                print('  STEP', st.get('name'), st.get('status'), (st.get('error') or '')[:400].replace('\n', ' | '), mk[:1500])
finally:
    shutil.rmtree(d, ignore_errors=True)
