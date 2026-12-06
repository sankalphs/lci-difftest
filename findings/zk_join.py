"""Join lci plan verdicts (out/zk-all/files-plan.json) with GitHub verdicts (out/<fx>/files-gh.json).

  python findings/zk_join.py zk-ok zk-bad      prints stem | lci | gh | run | note; DIFF rows first
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
loc = json.load(open(os.path.join(ROOT, 'out', 'zk-all', 'files-plan.json')))
rows = []
for fx in sys.argv[1:]:
    gh = json.load(open(os.path.join(ROOT, 'out', fx, 'files-gh.json')))
    wd = os.path.join(ROOT, 'fixtures', fx, '.github', 'workflows')
    for f in sorted(os.listdir(wd)):
        if f.startswith('called'):
            continue
        stem = f[:-4]
        lv = 'accept' if loc[f]['exit'] == 0 else 'refuse'
        g = gh.get(stem) or gh.get('.github/workflows/' + f)
        if not g:
            gv, run, jobs = 'unknown', '', {}
        elif g['jobs']:
            gv, run, jobs = 'accept', g['run'], g['jobs']
        else:
            gv, run, jobs = ('refuse' if g['conclusion'] == 'failure' else g['conclusion']), g['run'], {}
        rows.append((lv != gv, stem, lv, gv, run, jobs, loc[f]['error'][:110]))
for r in sorted(rows, key=lambda r: (not r[0], r[1])):
    print(('DIFF ' if r[0] else 'same ') + ' | '.join(str(x) for x in r[1:]))
