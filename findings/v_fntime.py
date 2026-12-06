"""Time lci on nested function calls. Usage: python fntime.py <workdir> <name>=<depth>..."""
import os
import subprocess
import sys
import time

work = sys.argv[1]
INNER = {'format': "format('{0}', ", 'tojson': 'toJSON(', 'contains': "contains('z', ",
         'paren': '(', 'join': 'join(', 'eq': "'z' == "}
os.makedirs(os.path.join(work, '.github', 'workflows'), exist_ok=True)
if not os.path.isdir(os.path.join(work, '.git')):
    subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=work, check=True)
for spec in sys.argv[2:]:
    fn, d = spec.split('=')
    d = int(d)
    if fn == 'eq':
        e = '${{ ' + INNER[fn] * d + "'z'" + ' }}'
    else:
        e = '${{ ' + INNER[fn] * d + "'z'" + ')' * d + ' }}'
    wf = f'.github/workflows/{fn}{d}.yml'
    with open(os.path.join(work, wf), 'w', newline='\n') as f:
        f.write(f'name: {fn}{d}\non: push\njobs:\n  m:\n    runs-on: windows-latest\n    steps:\n      - run: echo "{e}"\n')
    subprocess.run(['git', 'add', '-A'], cwd=work, check=True)
    subprocess.run(['git', '-c', 'user.email=a@b', '-c', 'user.name=t', 'commit', '-qm', spec], cwd=work)
    t = time.time()
    try:
        p = subprocess.run(['lci', 'run', '--json', '--no-cache', '--workflow', wf], cwd=work,
                           capture_output=True, timeout=90)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        rc = 'TIMEOUT'
    print(spec, rc, round(time.time() - t, 1), flush=True)
