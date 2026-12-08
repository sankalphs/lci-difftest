"""Move `if:` lines that lci refuses at load from a bulk if-file into per-file yw-ifx1 cases.

python findings/yw_ifloop.py fixtures/yw-sites1 ifs.yml
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

src, fname = sys.argv[1], sys.argv[2]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IFX = os.path.join(ROOT, 'fixtures', 'yw-ifx1', '.github', 'workflows')
xlist = os.path.join(ROOT, 'findings', 'yw_ifx.json')
TEMPLATE = open(os.path.join(IFX, 'ifx00.yml'), encoding='utf-8').read()
path = os.path.join(src, '.github', 'workflows', fname)
for _ in range(40):
    d = tempfile.mkdtemp(prefix='yw-plan-')
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    shutil.copy(path, os.path.join(d, '.github', 'workflows', fname))
    g = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
    subprocess.run(g + ['init', '-q'], check=True)
    subprocess.run(g + ['add', '-A'], check=True)
    subprocess.run(g + ['commit', '-qm', 'x'], check=True)
    p = subprocess.run(['lci', 'plan', '--json'], cwd=d, capture_output=True, text=True, encoding='utf-8')
    shutil.rmtree(d, ignore_errors=True)
    j = json.loads(p.stdout)
    err = j.get('error')
    if not err:
        print('plan ok')
        break
    line = err.get('details', {}).get('line')
    lines = open(path, encoding='utf-8').read().split('\n')
    txt = lines[line - 1]
    m = re.match(r'^        if: (.*)$', txt)
    if not m:
        print('not an if line', line, txt, err['message'])
        break
    X = json.load(open(xlist))
    n = len(X)
    X.append(m.group(1))
    json.dump(X, open(xlist, 'w'), indent=0)
    t = TEMPLATE.replace('ifx00', f'ifx{n:02d}').replace('IFX00', f'IFX{n:02d}').replace("if: ${{ 'x' }}", 'if: ' + m.group(1))
    open(os.path.join(IFX, f'ifx{n:02d}.yml'), 'w', newline='\n', encoding='utf-8').write(t)
    lines[line - 1] = f"        if: \"'removed-ifx{n:02d}'\""
    open(path, 'w', newline='\n', encoding='utf-8').write('\n'.join(lines))
    print('moved line', line, m.group(1), '->', f'ifx{n:02d}', '|', err['message'][:90])
