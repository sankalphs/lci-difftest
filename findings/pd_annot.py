#!/usr/bin/env python3
"""PD: compare GitHub annotations with lci annotations of a Linux run. python3 findings/pd_annot.py <fixture>... (DIFFTEST_WORK as in linux_host.py)"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import o_annot_cmp as o
for fx in sys.argv[1:]:
    d = os.path.join(o.ROOT, 'out', fx)
    gh = json.load(open(os.path.join(d, 'gh.json')))
    work = json.load(open(os.path.join(d, 'linux.json')))['work']
    fs = glob.glob(os.path.join(work, '.git', 'lci', 'runs', '*', 'result.json'))
    lci = o.lci_ann(json.load(open(sorted(fs)[-1])))
    for k, j in gh['jobs'].items():
        g, l = sorted(o.gh_ann(j['url'].rsplit('/', 1)[1])), sorted(lci.get(k, []))
        print('==', fx, k, 'MATCH' if g == l else 'DIFF', len(g), len(l))
        for a in g:
            if a not in l: print('  GitHub only', a)
        for a in l:
            if a not in g: print('  lci only   ', a)
