#!/usr/bin/env python3
"""TM: lci plan (main) at every fx/we-sk case head of findings/we_skip.json; compare 'skip:marker' with GitHub's run count.
Usage: tm_weall.py <clone of lci-difftest (we_plan.sh made it)> <lci>. Only cases on branch refs (fast-forward from the first parent)."""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
clone, lci = sys.argv[1], sys.argv[2]
cases = json.load(open(os.path.join(ROOT, 'findings', 'we_skip.json'), encoding='utf-8'))['cases']
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
g = lambda *a: subprocess.run(['git', '-C', clone] + list(a), capture_output=True, text=True, env=env)  # noqa: E731
bad = 0
for c in cases:
    ref, sha = c.get('ref') or '', c.get('sha') or ''
    if not ref.startswith('fx/') or not sha:
        print('SKIPCASE', c.get('id'), ref)
        continue
    if g('cat-file', '-e', sha + '^{commit}').returncode:
        g('fetch', '-q', 'origin', sha)
    gh_runs = max((len(x.get('runs') or []) for x in c.get('gh') or []), default=None)
    g('checkout', '-q', '-f', '-B', ref, sha)
    g('update-ref', 'refs/remotes/origin/' + ref, sha + '^1')
    p = subprocess.run([lci, 'plan', '--json'], cwd=clone, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        r = json.loads(p.stdout).get('result') or {}
        st = sorted({(w.get('reason') or w.get('status')) for w in r.get('workflows', []) if w.get('filter') == 'match'})
    except Exception as e:  # noqa: BLE001
        st = ['ERR ' + str(e)[:60]]
    lci_skip = st == ['skip:marker']
    ok = (gh_runs == 0) == lci_skip
    bad += not ok
    print('OK ' if ok else 'DIFF', c['id'], f'gh_runs={gh_runs}', 'lci=' + ','.join(st), repr(c.get('msg', ''))[:70])
print('diffs', bad)
