"""Metamorphic: put hashFiles('nope') (always '') into literals of random expressions, or wrap parts in (true && X), case(true, X, 0), fromJSON(toJSON(X)). meta.py <seed> <n> <hf|and|case|or>"""
import re, random, sys, gen, cmp
seed, n, mode = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
r = random.Random(seed); cs = []
for c in gen.cases(seed, n, False, uni=False, hf=False):
    e = c['e']; toks = [m for m in re.finditer(r"'(?:[^']|'')*'", e)]
    toks = [m for m in toks if not (e[max(0, m.start() - 7):m.start()].lower().endswith('format('))]
    if not toks: continue
    m = r.choice(toks); lit = m.group(0); body = lit[1:-1]
    if mode == 'hf': rep = r.choice(["format('{0}%s', hashFiles('nope'))" % body.replace('{', '{{').replace('}', '}}'), "(hashFiles('nope') || %s)" % lit, "(hashFiles('h.txt') && %s)" % lit])
    elif mode == 'and': rep = '(true && %s)' % lit
    elif mode == 'or': rep = '(false || %s)' % lit
    else: rep = 'case(true, %s, 0)' % lit
    e = e[:m.start()] + rep + e[m.end():]
    if len(e) < 220: cs.append({'id': 'M%d' % len(cs), 'e': e})
import os
ds = cmp.diffs(cs); x = os.environ.get('SKIP'); ds = [d for d in ds if not x or not re.search(x, d[0]['e'] + ' lci=' + d[1]['v'] + ' js=' + d[2]['v'], re.S)]
print(len(cs), 'cases', len(ds), 'diffs')
for c, a, b in sorted(ds, key=lambda t: len(t[0]['e']))[:int(os.environ.get('SHOW', 40))]: print(c['e'], '\n   lci', repr(a['v'][:120]), a.get('err', '')[-120:], '\n   js ', repr(b['v'][:120]), b.get('err', '')[:80])
