#!/usr/bin/env python3
"""MT: stored clean lci runs (linux.json) against the GitHub run of the same commit, for every state."""
import json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mt_run as R, mt_gen as G
n = 0
for f in G.FX:
    for i, (lab, _) in enumerate(G.FX[f]['states'], 1):
        d = R.D.out_dir(R.oname(f, i))
        g, l = (json.load(open(os.path.join(d, x))) for x in ('gh.json', 'linux.json'))
        n += 1
        print(f, i, lab, g['runs'][0]['url'], R.diffs(g, l) or 'MATCH')
print(n, 'states')
