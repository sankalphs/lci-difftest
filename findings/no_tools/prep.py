#!/usr/bin/env python3
"""NO prep: project from the collection -> fixture. Usage: prep.py <src-dir> <fixture-dir> <spec.json>
spec: {"wf": {"test.yml": {"jobs": ["a"], "sub": [[regex, repl], ...]}}, "drop": [globs], "exec": [paths], "ignore_markers": [...]}
Keeps the text of each workflow: only the on: block, the jobs that are not listed and the subs change."""
import sys, os, re, json, shutil, yaml, fnmatch
src, dst, sp = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
assert os.path.realpath(dst).startswith('/path/to/lci-difftest/fixtures/no-')
if os.path.isdir(dst): shutil.rmtree(dst)
drop = sp.get('drop', [])
def ign(d, ns): return [n for n in ns if n in ('.git', '.pre-commit-ci.yaml') or any(fnmatch.fnmatch(os.path.relpath(os.path.join(d, n), src), g) for g in drop)]
shutil.copytree(src, dst, ignore=ign, symlinks=True)
W = dst + '/.github/workflows'
for f in os.listdir(dst + '/.github'):
    p = dst + '/.github/' + f
    if f not in ['workflows', 'actions'] + sp.get('keep_github', []): shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
for f in os.listdir(W):
    if f not in sp['wf']: os.remove(W + '/' + f)
for f, o in sp['wf'].items():
    t = open(W + '/' + f).read(); L = t.split('\n'); root = yaml.compose(t); rm = set(); rep = {}
    ks = [(k, v) for k, v in root.value]
    def end(nodes, i, last): return nodes[i + 1][0].start_mark.line if i + 1 < len(nodes) else last
    for i, (k, v) in enumerate(ks):
        e = end(ks, i, len(L))
        if k.value == 'on' and not o.get('keep_on'):
            a = k.start_mark.line; rm |= set(range(a, e)); rep[a] = 'on:\n  push:\n    branches: ["fx/**"]\n'
        if k.value == 'jobs':
            for n, (jk, jv) in enumerate(v.value):
                if o.get('jobs') and jk.value not in o['jobs']: rm |= set(range(jk.start_mark.line, end(v.value, n, e)))
    t = '\n'.join(rep[i] if i in rep else l for i, l in enumerate(L) if i in rep or i not in rm)
    for a, b in o.get('sub', []):
        t, n = re.subn(a, b, t, flags=re.M | re.S); assert n, (f, a)
    y = yaml.safe_load(t); open(W + '/' + f, 'w').write(t.rstrip() + '\n')
    print(f, {j: v.get('strategy', {}).get('matrix') for j, v in y['jobs'].items()})
json.dump({'exec': sp.get('exec', []), 'ignore_markers': sp.get('ignore_markers', [])}, open(dst + '/difftest.json', 'w'))
