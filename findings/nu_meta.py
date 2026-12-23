"""NU: metamorphic check, lci against lci: a change that keeps the meaning must keep every value.   nu_meta.py <fixture> <t1|t2|t3>
t1: `if: github.event_name == 'push'` on each job and step without `if:`; t2: no `if:` as `if: success()`, `if: X` as `if: success() && (X)` when X has no status function.
t3: each workflow w is called by a new workflow with one job `w`, `if:` true and `secrets: inherit`."""
import glob, json, os, re, shutil, subprocess, sys, time
import yaml
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + '/findings')
fx, mode = sys.argv[1:3]
import nu_modes as M
L, run, side, cmp = M.L, M.run, M.side, M.cmp
from nu_reduce_yaml import load
S = os.environ['NUS']
W = f'{S}/meta/{fx}-{mode}-{int(time.time())}'
os.makedirs(S + '/meta', exist_ok=True)
shutil.copytree(f'{R}/fixtures/{fx}', W, symlinks=True)
FN = re.compile(r'\b(success|failure|cancelled|always)\s*\(', re.I)
for p in glob.glob(W + '/.github/workflows/*.yml'):
    d = load(p)
    for j in d['jobs'].values():
        items = [j] + [s for s in j.get('steps') or [] if not ({'wait', 'wait-all', 'cancel', 'parallel'} & set(s))]
        for x in items:
            if mode == 't1' and 'if' not in x:
                x['if'] = "github.event_name == 'push'"
            if mode == 't2' and isinstance(x.get('if'), str) and not FN.search(x['if']):
                x['if'] = 'success() && (' + re.sub(r'^\$\{\{(.*)\}\}$', r'\1', x['if'].strip()) + ')'
            if mode == 't2' and 'if' not in x:
                x['if'] = 'success()'
    n = os.path.basename(p)
    if mode == 't3' and re.match(r'w\d*\.yml$', n):
        d['on'] = {'workflow_call': {}}
        yaml.safe_dump({'name': d.get('name', n), 'on': 'push', 'jobs': {'w': {'if': "github.event_name == 'push'", 'uses': './.github/workflows/' + n, 'secrets': 'inherit'}}},
                       open(os.path.dirname(p) + '/top' + n, 'w'), sort_keys=False)
    yaml.safe_dump(d, open(p, 'w'), sort_keys=False, allow_unicode=True)
env = L.clean_env()
for a in (['init', '-q', '-b', 'fx/' + fx], ['remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'], ['add', '-A'],
          ['-c', 'user.name=d', '-c', 'user.email=d@example.invalid', 'commit', '-qm', 'x']):
    subprocess.run(['git', *a], cwd=W, env=env, check=True)
b = run(W, env, '--no-cache', '--parallel', '4')
w = json.load(open(f'{R}/out/{fx}/linux.json'))['work']
a = side(os.path.dirname(glob.glob(w + '/.git/lci/runs/*/result.json')[0]))
b = {re.sub(r'^top(w\d*\.yml)/w/', r'\1/', k): v for k, v in b.items() if mode != 't3' or '/w/' in k}
cmp(a, b, 'harness / ' + mode)
