#!/usr/bin/env python3
"""NO static pass: for each collected project make a git repo and run list/plan (4 events) with two lci builds.
Usage: DT_HOME=.. python3 static.py <col-dir> <shard> <nshards>   env: LCIS=new=path,old=path"""
import sys, os, json, re, subprocess, collections
sys.path.insert(0, '/path/to/lci-difftest/harness'); import linux_host as H
C = os.path.abspath(sys.argv[1]); sh, ns = int(sys.argv[2]), int(sys.argv[3])
L = dict(x.split('=') for x in os.environ['LCIS'].split(','))
E = H.clean_env(); E['TMPDIR'] = os.environ['TMPDIR']; E['LCI_DOCKER'] = '0'
def run(a, d): 
    try: p = subprocess.run(a, cwd=d, env=E, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return -99, '', 'TIMEOUT'
os.makedirs(C + '/plan', exist_ok=True)
for i, n in enumerate(sorted(os.listdir(C + '/src'))):
    if i % ns != sh: continue
    d = C + '/src/' + n
    if not os.path.isdir(d + '/.git'):
        t = ''.join(open(d + '/.github/workflows/' + f, errors='replace').read() for f in os.listdir(d + '/.github/workflows') if f.endswith(('.yml', '.yaml')))
        c = collections.Counter(re.findall(r'\b(main|master|develop|trunk)\b', t)); b = c.most_common(1)[0][0] if c else 'main'
        for a in (['git', 'init', '-q', '-b', b], ['git', 'add', '-A', '-f'], ['git', 'commit', '-qm', 'import']):
            r = run(a, d); assert r[0] == 0, (n, a, r)
    o = {}
    for k, lci in L.items():
        for ev in ('list', 'push', 'pull_request', 'schedule', 'workflow_dispatch'):
            a = [lci, 'list', '--json'] if ev == 'list' else [lci, 'plan', '--json', '--os-policy', 'all', '--event', ev]
            rc, so, se = run(a, d)
            try: so = json.loads(so)
            except ValueError: so = {'raw': so[-3000:]}
            o[k + ':' + ev] = {'rc': rc, 'out': so, 'err': se[-1500:]}
    json.dump(o, open(C + '/plan/' + n + '.json', 'w'))
print('done', sh)
