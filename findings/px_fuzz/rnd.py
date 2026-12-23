"""Random splices: a subtree (or key) of one fixture workflow is put at a random place of another one. rnd.py <n> <seed> -> $PXDIR/rnd-<seed>.json"""
import sys, json, random, glob, yaml, os
from pxlib import *
import gen
n, seed = int(sys.argv[1]), int(sys.argv[2]); R = random.Random(seed)
F = [f for f in glob.glob(HERE + '/../../fixtures/*/.github/workflows/*.y*ml') if os.path.getsize(f) < 5000]
roots, pool = [], {}
def collect(nd, key):
    if nd.k == 'm':
        for k, v in nd.v:
            pool.setdefault(k.strip('"\''), []).append(v); collect(v, k)
    elif nd.k == 'l':
        for v in nd.v:
            pool.setdefault(key + '[]', []).append(v); collect(v, key + '[]')
R.shuffle(F)
for f in F[:4000]:
    try:
        src = open(f, encoding='utf-8').read()
        if '&' in src or '\t' in src: continue
        nd = gen.build(yaml.compose(src), src)
        roots.append((os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(f)))) + '/' + os.path.basename(f), nd)); collect(nd, '')
    except Exception: pass
print(len(roots), 'files', len(pool), 'keys')
keys = [k for k in pool if len(pool[k]) > 5]
C = {}
while len(C) < n:
    name, nd = R.choice(roots)
    slots = list(gen.nodes(nd)); ms = [m for m in gen.maps(nd)]
    if not slots or not ms: continue
    undo, note = [], []
    for _ in range(R.choice((1, 1, 1, 2, 3))):
        o = R.random()
        if o < .35:   # same-key swap
            p, h, i, v = R.choice(slots); k = p.split('/')[-1]
            if k.isdigit(): k = p.split('/')[-2] + '[]'
            c = pool.get(k)
            if c: undo.append((h, i, h[i])); h[i] = R.choice(c); note.append('swap ' + p)
        elif o < .6:  # value of another key
            p, h, i, v = R.choice(slots); k = R.choice(keys); undo.append((h, i, h[i])); h[i] = R.choice(pool[k]); note.append(f'{p}:={k}')
        elif o < .85:  # add key
            p, m = R.choice(ms); k = R.choice(keys)
            if k.endswith('[]') or not k: continue
            old = m.v; m.v = old + [[k if k.replace('-', '').replace('_', '').isalnum() else gen.q(k), R.choice(pool[k])]]; undo.append((m, None, old)); note.append(f'{p}+{k}')
        else:  # delete
            p, m = R.choice(ms)
            if m.v: old = m.v; x = R.randrange(len(old)); m.v = old[:x] + old[x + 1:]; undo.append((m, None, old)); note.append(f'{p}-{old[x][0]}')
    try: t = gen.text(nd)
    except RecursionError: t = None
    for h, i, v in reversed(undo):
        if i is None: h.v = v
        else: h[i] = v
    if t and len(t) < 20000: C[f'{len(C)}|{name}|' + ' ; '.join(note)] = t
L, O = lci(C), oracle(C)
D = {k: [L[k], O[k], C[k]] for k in C if L[k]['ok'] != O[k]['ok'] or L[k].get('phase') in ('PANIC', 'HANG')}
json.dump(D, open(f'{PX}/rnd-{seed}.json', 'w'))
print(len(C), 'both ok', sum(L[k]['ok'] and O[k]['ok'] for k in C), 'disagree', len(D))
