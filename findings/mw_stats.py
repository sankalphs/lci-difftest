#!/usr/bin/env python3
"""mw_stats.py [-v]  numbers over all compared runs ($MW/res x $MW/gh): jobs red on both sides, same first failed step, same exit code, same number of error annotations."""
import collections, glob, json, os, re, sys
import mw_cmp as C
MW = C.MW; T = collections.Counter(); V = '-v' in sys.argv
for m in sorted(glob.glob(MW + '/res/*/meta.json')):
    d = os.path.basename(os.path.dirname(m)); fx, mode = d.rsplit('-', 1); g = f'{MW}/gh/{fx}.json'
    if not os.path.exists(g) or not os.path.exists(f'{MW}/res/{d}/run/result.json'): continue
    G = json.load(open(g))['jobs']; D = json.load(open(f'{MW}/res/{d}/run/result.json')); T['runs'] += 1
    an = collections.Counter((a['job'], a['leg']) for a in D.get('annotations') or [] if a['level'] == 'error')
    for j in D['jobs']:
        for l in j.get('legs') or []:
            v = G.get(j['key'].split('/')[0] + '/' + l['name'])
            if not v or not l.get('steps'): continue
            T['jobs'] += 1
            if v['c'] != l['status']: T['other conclusion'] += 1; continue
            if v['c'] != 'failure': continue
            T['red on both'] += 1
            gs = [n for n in v['steps'] if n[2] == 'failure' and not C.SKIP.match(n[1])]; ls = [s for s in l['steps'] if s['conclusion'] == 'failure' and not s['name'].startswith('Post ')]
            pos = lambda L, x: [y for y in L].index(x)
            ga = [n for n in v['steps'] if not C.SKIP.match(n[1])]; la = [s for s in l['steps'] if not s['name'].startswith('Post ')]
            a = [ga.index(x) for x in gs]; b = [la.index(x) for x in ls]
            if a == b: T['same failed steps'] += 1
            else:
                T['other failed steps'] += 1
                if V: print('STEPS', d, j['key'], l['name'], a, b)
            ec = re.findall(r'##\[error\]Process completed with exit code (\d+)', v['log']); lc = [str(s['exit_code']) for s in ls if s['exit_code'] > 0 and s['exit_code'] is not None]
            if ec:
                T['exit code on GitHub'] += 1
                if set(ec) >= set(lc) and lc: T['same exit code'] += 1
                elif V: print('EXIT', d, j['key'], l['name'], ec, lc)
            n = sum(x['annotation_level'] == 'failure' for x in v.get('ann') or [])
            T['same number of error annotations' if n == an[(j['key'], l['index'])] else 'other number of error annotations'] += 1
            if V and n != an[(j['key'], l['index'])]: print('ANN', d, j['key'], l['name'], n, an[(j['key'], l['index'])])
print(dict(T))
