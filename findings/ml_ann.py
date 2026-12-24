#!/usr/bin/env python3
"""ml_ann.py <fixture>: annotations of each job, GitHub against the last lci run (default mode)."""
import glob, json, os, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n = sys.argv[1]
g = json.load(open(f'{R}/out/{n}/gh.json'))
w = json.load(open(f'{R}/out/{n}/ml-default.json'))['work']
fs = sorted(glob.glob(w + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
res = json.load(open(fs[-1]))
for k, j in g['jobs'].items():
    a = json.loads(subprocess.run(['gh', 'api', f'repos/sankalphs/lci-difftest/check-runs/{j["url"].split("/")[-1]}/annotations'], capture_output=True, text=True).stdout or '[]')
    G = [(x['annotation_level'], x['path'], x['start_line'], x['message'][:200]) for x in a]
    L = []
    for jj in res.get('jobs', []):
        for l in jj.get('legs', []):
            if jj['key'].split('/')[0] + '/' + l.get('name', '') == k:
                L += [(x.get('level'), x.get('file') or x.get('path'), x.get('line'), (x.get('message') or '')[:200]) for x in (l.get('annotations') or [])]
                for s in l.get('steps', []): L += [(x.get('level'), x.get('file') or x.get('path'), x.get('line'), (x.get('message') or '')[:200]) for x in (s.get('annotations') or [])]
    print('#', k); print(' GH '); [print('   ', x) for x in G]; print(' LCI'); [print('   ', x) for x in L]
print([x for x in res if 'annot' in x], (res.get('annotations') or [])[:30])
