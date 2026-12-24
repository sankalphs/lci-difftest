"""MN: random expressions in the places that GitHub's server evaluates (job `name:`, `if:`, `continue-on-error:`, `timeout-minutes:`), next to the same expression in a step env.
   python3 findings/mn_srv.py <new fixture> <seed> [jobs]"""
import io, contextlib, json, os, random, re, sys
fx, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 80
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mn_expr.py')).read().split('\nPLACES = ')[0]
sys.argv = [sys.argv[0], fx, str(seed)]
exec(src)
x = lambda e: '${{ ' + e + ' }}'
ok = lambda e: 'matrix' not in e and 'strategy' not in e
MX = {'include': [{'s': 'a b', 'n': 7, 'b': False, 'z': None, 'f': 1.5, 'sk': 's', 'a': ['x', 2, None], 'o': {'k': 'v', 's': 'os', 'l': [{'m': 1}, {'m': 'zwei', 'q': []}, 3]}}]}
d = {'name': fx, 'on': 'push', 'jobs': {'p': {'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'outputs': {'s': 'str é', 'n': '42', 'e': '${{ null }}', 'j': '{"v":1.0,"w":{"x":"<y>"},"l":["l0",{"m":5}]}'}, 'steps': [{'run': 'true'}]}}}
env = {}
for i in range(n):
    e = sc(r.choice([1, 2, 2, 3]))
    while 'toJSON' in e and ('matrix' in e or 'needs' in e):       # key order of a context: ADR 0117
        e = sc(2)
    f = sc(r.choice([1, 2, 3]))
    while not ok(f):
        f = sc(2)
    g = sc(2)
    env[f'I{i:02}'] = x(f'!!({f})')
    d['jobs'][f'k{i:02}'] = {'name': f'k{i:02} <{x(e)}>', 'needs': 'p', 'if': x(f) if i % 2 and f[0] != "'" else f'({f}) && true', 'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'continue-on-error': x(f'!!({g})'), 'strategy': {'matrix': MX},
                             'steps': [{'name': 's', 'shell': 'python', 'env': {'A': x(e), 'G': x(f'!!({g})')}, 'run': "import json, os\nprint('DIFF::a=' + json.dumps([os.environ['A'], os.environ['G']]))\n"}, {'name': 'f', 'run': 'exit 1'}] if i % 3 == 0 else
                             [{'name': 's', 'shell': 'python', 'env': {'A': x(e)}, 'run': "import json, os\nprint('DIFF::a=' + json.dumps([os.environ['A']]))\n"}]}
d['jobs']['all'] = {'needs': ['p'], 'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'steps': [{'name': 's', 'shell': 'python', 'env': env, 'run': "import os\nfor k in sorted(os.environ):\n    if k[0] == 'I' and k[1:].isdigit():\n        print(f'DIFF::{k}=' + os.environ[k])\n"}]}
d['jobs']['res'] = {'needs': [k for k in d['jobs'] if k[0] == 'k'], 'if': 'always()', 'runs-on': 'ubuntu-latest', 'timeout-minutes': 3, 'steps': [{'name': 's', 'shell': 'python', 'env': {'N': '${{ toJSON(needs) }}'}, 'run': "import json, os\nfor k, v in sorted(json.loads(os.environ['N']).items()):\n    print(f'DIFF::{k}=' + v['result'])\n"}]}
F = f'{ROOT}/fixtures/{fx}'
os.makedirs(F + '/.github/workflows', exist_ok=True)
json.dump(d, open(F + '/.github/workflows/s.yml', 'w'), indent=1, ensure_ascii=False)
