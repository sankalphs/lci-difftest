"""VY: run one case file of a fixture with lci and print the step logs that hold errors.

  python findings/vy_one.py <fixture> <case.yml> [lci binary]
"""
import json, os, subprocess, sys, tempfile
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vy_tool  # noqa: E402

name, case = sys.argv[1], sys.argv[2]
binary = sys.argv[3] if len(sys.argv) > 3 else 'lci'
src = os.path.join(vy_tool.ROOT, 'fixtures', name)
d = tempfile.mkdtemp(prefix='vy-')
try:
    import shutil
    shutil.copytree(src, d, dirs_exist_ok=True)
    wd = os.path.join(d, '.github', 'workflows')
    body = open(os.path.join(wd, case), 'rb').read()
    for g in os.listdir(wd):
        if g != case and not (g.startswith('_') and g.encode() in body):
            os.remove(os.path.join(wd, g))
    git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
    subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
    subprocess.run(git + ['add', '-A'], check=True)
    subprocess.run(git + ['commit', '-qm', 'x'], check=True)
    p = subprocess.run([binary, 'run', '--json', '--no-cache', '--os-policy', 'all', '--parallel', '1'], cwd=d,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    j = json.loads(p.stdout)
    print('exit', p.returncode, (j.get('error') or {}).get('message', ''))
    r = j.get('result') or {}
    for f in r.get('failures') or []:
        print('FAIL', f.get('job'), f.get('step'), '\n  ' + '\n  '.join((f.get('tail') or [])[-6:]))
finally:
    vy_tool._rmtree(d)
