#!/usr/bin/env python3
"""NN: compare out/<fixture>/nn-<mode>.json with gh.json. nn_cmp.py <fixture> <mode>... [--job re] ; equal diffs of several jobs are grouped"""
import json, os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/harness')
import difftest as D
n, modes = sys.argv[1], sys.argv[2:]
g = json.load(open(f'{ROOT}/out/{n}/gh.json'))
print(n, [(r['id'], r['conclusion']) for r in g['runs']])
for mode in modes:
    j = json.load(open(f'{ROOT}/out/{n}/nn-{mode}.json'))['jobs']
    out = collections.OrderedDict()
    for k in sorted(set(g['jobs']) | set(j)):
        a, b = g['jobs'].get(k), j.get(k)
        if not a or not b:
            out.setdefault(('only in ' + ('lci' if b else 'GitHub'), (b or {}).get('c') or a['conclusion'] if not b else b['c']), []).append(k); continue
        if a['conclusion'] != b['c']:
            out.setdefault(('CONCLUSION gh=%s lci=%s %s' % (a['conclusion'], b['c'], b['r']),), []).append(k)
        gs = [s for s in a['steps'] if not D.SKIP_GH_STEPS.match(s[0])]
        ls = [s for s in b['s'] if not D.SKIP_GH_STEPS.match(s[0] or '')]
        for x, y in zip(gs, ls):
            if x[1] != y[1]:
                out.setdefault(('STEP %s: gh=%s lci=%s' % (x[0][:70], x[1], y[1]),), []).append(k)
        if len(gs) != len(ls):
            out.setdefault(('STEP COUNT', len(gs), len(ls)), []).append(k)
        for q in sorted(set(a['markers']) | set(b['m'])):
            x, y = a['markers'].get(q), b['m'].get(q)
            if x != y:
                out.setdefault((q, 'gh  ' + str(x)[:600], 'lci ' + str(y)[:600]), []).append(k)
    print('##', mode, 'MATCH' if not out else '')
    for k, v in out.items():
        print('-', '\n     '.join(map(str, k)), '\n     in', ', '.join(v)[:300])
