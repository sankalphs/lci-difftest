#!/usr/bin/env python3
"""Compare a covering-array fixture case by case: mo_cmp.py <fixture> <tag> [-m] [-k what-regex]
GitHub: out/<fx>/gh.json and gh-*.log; lci: out/<fx>/<tag>.json (mo_local.py). -m also compares warnings and errors.
Differences of the same (what, GitHub, lci) are one group with the inputs that all its cases share."""
import collections, glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ')
args = [a for a in sys.argv[1:] if not a.startswith('-')]
fx, tag = args[:2]
msgs = '-m' in sys.argv
kre = re.compile(sys.argv[sys.argv.index('-k') + 1]) if '-k' in sys.argv else None
if kre:
    args.remove(kre.pattern)
d = os.path.join(ROOT, 'out', fx)
g, l = json.load(open(d + '/gh.json')), json.load(open(d + f'/{tag}.json'))
rows = json.load(open(f'{ROOT}/findings/mo_rows/{fx[3:]}.json'))['rows']


def ghm():
    out = {}
    for f in glob.glob(d + '/gh-*.log'):
        cur, seen = [], {}
        for ln in open(f, encoding='utf-8', errors='replace').read().split('\n'):
            ln = TS.sub('', ln.rstrip('\r'))
            if ln.startswith('##[group]Run '):
                continue
            m = re.match(r'##\[(warning|error)\](.*)', ln)
            if m:
                cur.append(m.group(1) + ': ' + m.group(2))
            m = re.match(r'DIFF::(\w+)\.outcome=', ln)
            if m and m.group(1) not in out:
                out[m.group(1)] = cur
                cur = []
    return out


def lcm():
    out = {}
    for j in l['jobs'].values():
        for s in j['steps']:
            if s['name'] in rows:
                out[s['name']] = [m.group(1) + ': ' + m.group(2) for m in re.finditer(r'^##\[(warning|error)\](.*)$', s['log'], re.M)]
    return out


gm, lm = {}, {}
for j in g['jobs'].values():
    gm.update(j['markers'])
for j in l['jobs'].values():
    lm.update(j['markers'])
def norm(k, v):
    if v is None:
        return v
    v = re.sub(r'lci-permissions@', '', v)
    v = re.sub(r'core\.repositoryformatversion=\d;', '', v)
    v = v.replace('/home/runner', 'H')
    return re.sub(r'includeif\.[^;]*;', 'INCLUDEIF;', re.sub(r'(includeif\.[^;]*;)+', 'includeif.x;', v))


for k in list(lm):
    lm[k] = lm[k].replace('"cache-matched-key":"",', '')
for m_ in (gm, lm):
    for k in list(m_):
        m_[k] = norm(k, m_[k])
        if k.endswith(('.nref', '.ntag')):
            del m_[k]
for k in sorted(set(g['jobs']) | set(l['jobs'])):
    a, b = g['jobs'].get(k, {}).get('conclusion'), l['jobs'].get(k, {}).get('conclusion')
    if a != b:
        print('JOB', k, 'gh', a, 'lci', b, l['jobs'].get(k, {}).get('error', '')[:200])
    if a == 'failure' or b == 'failure':
        print('  gh failed steps', [s for s in g['jobs'].get(k, {}).get('steps', []) if s[1] == 'failure'][:5])
print('lci error', l['error'], 'gaps', json.dumps(l['gaps'])[:500])
groups = collections.defaultdict(list)
gx, lx = (ghm(), lcm()) if msgs else ({}, {})
n = 0
decl = collections.Counter()
for c in rows:
    ks = {k for k in set(gm) | set(lm) if k.startswith(c + '.')}
    n += len(ks)
    if gm.get(c + '.outcome') != lm.get(c + '.outcome'):
        ks = {c + '.outcome'}  # the rest follows from it
    if c + '.nogit' in ks and gm.get(c + '.nogit') != lm.get(c + '.nogit') or c + '.nodir' in ks and gm.get(c + '.nodir') != lm.get(c + '.nodir'):
        ks = {c + '.nogit', c + '.nodir'}
    for k in ks:
        w = k.split('.', 1)[1]
        if gm.get(k) != lm.get(k) and not (kre and not kre.search(w)):
            groups[(w, gm.get(k), lm.get(k))].append(c)
    if msgs:
        for m_ in (gx, lx):
            for x in m_.get(c, []):
                if re.match(r"warning: (Unexpected input|Input '.*has been dep)", x):
                    decl[('gh' if m_ is gx else 'lci', rows[c].get('ver'), re.sub(r', valid.*', '', x)[:80])] += 1
            m_[c] = [re.sub(r'(?i)\b(mo-)\d{9,}', r'\1RUN', x) for x in m_.get(c, []) if not re.match(r"warning: (Unexpected input|Input '.*has been dep)", x)]
    if msgs and gx.get(c, []) != lx.get(c, []):
        groups[('MSG', '\n        '.join(gx.get(c, ['?'])), '\n        '.join(lx.get(c, ['?'])))].append(c)
print('declaration warnings', {x: sum(v for k, v in decl.items() if k[0] == x) for x in ('gh', 'lci')})
print(len(rows), 'cases', n, 'values', len(groups), 'groups')
for (w, a, b), cs in sorted(groups.items(), key=lambda x: (x[0][0], -len(x[1]))):
    com = dict(rows[cs[0]])
    for c in cs[1:]:
        com = {k: v for k, v in com.items() if rows[c].get(k) == v}
    print(f'\n[{w}] x{len(cs)} {" ".join(cs[:6])}\n   gh : {str(a)[:700]}\n   lci: {str(b)[:700]}\n   common: {com}' + ('' if len(cs) > 1 else ''))
