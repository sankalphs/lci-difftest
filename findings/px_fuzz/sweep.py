"""Run all mutations of a seed through lci and the oracle; store verdicts. Usage: sweep.py <seed>..."""
import sys, json, gen
from pxlib import *
for s in sys.argv[1:]:
    c = dict(gen.gen(s))
    k = 'action' if s in gen.ACTIONS else 'wf'
    L, O = lci(c, k), oracle(c, k)
    json.dump({'L': L, 'O': O}, open(f'{PX}/sweep-{s}.json', 'w'))
    n = sum(1 for k in c if L[k]['ok'] != O[k]['ok'])
    print(s, len(c), 'disagree', n, 'lci-only-accept', sum(1 for k in c if L[k]['ok'] and not O[k]['ok']), flush=True)
