"""TO: print legs, step conclusions and step errors of the newest run of fixture argv[1] in a private state dir.
Usage: python to_legs.py <fx> [runs-dir]  (default: D:/to-scratch/to-state/state/runs; WSL: /var/tmp/to-state/state/runs)"""
import glob
import json
import os
import sys

fx = sys.argv[1]
runs = sys.argv[2] if len(sys.argv) > 2 else 'D:/to-scratch/to-state/state/runs'
for f in sorted(glob.glob(os.path.join(runs, '*', 'result.json')), key=os.path.getmtime, reverse=True):
    t = open(f, encoding='utf-8').read()
    if 'fx/' + fx + '"' not in t:
        continue
    print('run', os.path.dirname(f))
    r = json.loads(t)
    for j in r.get('jobs', []):
        for leg in j.get('legs') or []:
            print(leg.get('index'), leg.get('name'), leg.get('conclusion'))
            for i, s in enumerate(leg.get('steps', [])):
                if s.get('conclusion') == 'skipped':
                    continue
                print('   ', i, s.get('name'), s.get('conclusion'), (s.get('error') or '')[:240])
    break
