#!/usr/bin/env python3
"""Sums up the stored results: path class x mode, and what lci said. table.py [prefix...] (LO_WORK as in lo_run.py)"""
import collections, json, os, re, sys
W = os.path.join(os.environ['LO_WORK'], 'res', 'new')
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lo_run.py')).read()
ns = {'re': re}
exec(src[src.index('RULES = ['):src.index('def diffs')], ns)  # the same path classes
cls = ns['cls']
pre = tuple(sys.argv[1:]) or ('',)
LCI = re.compile(r'^(lci:|repo: files|repo: \.git$)')
modes = ('default', 'isolate', 'hosted')
n = collections.Counter(); c = collections.defaultdict(collections.Counter); said = collections.Counter(); hb = collections.defaultdict(collections.Counter)
out = collections.Counter(); named = collections.Counter(); ex = collections.defaultdict(list); sec = collections.Counter()
for fx in sorted(os.listdir(W)):
    if not fx.startswith(pre):
        continue
    for m in modes:
        p = os.path.join(W, fx, m)
        try:
            r = json.load(open(p + '.r1.json')); d = [json.loads(l) for l in open(p + '.d1')]
        except (OSError, ValueError):
            continue
        n[m] += 1
        ks = collections.defaultdict(set)
        for q, w, t in d:
            if '/telemetry/' in q or w == 'changed' and t == 'mtime' or q.startswith('/tmp/node-compile-cache') or q == '/var/tmp/systemctl.calls':
                continue
            if q == 'procs' and w == 'new' and 'defunct' in t:
                continue
            ks[cls(q)].add(w)
        for k in ks:
            c[k][m] += 1; ex[k].append(fx)
        o = {k for k in ks if not LCI.match(k)}
        ow = {k for k in o if 'changed' in ks[k] or 'gone' in ks[k]}
        if o:
            out[m] += 1
        if [w for w in r.get('warnings') or [] if str(w).startswith('home:')]:
            named[m] += 1
        try:
            a = dict(l.rstrip('\n').split('=', 1) for l in open(p + '.h0') if '=' in l); b = dict(l.rstrip('\n').split('=', 1) for l in open(p + '.h1') if '=' in l)
        except OSError:
            continue
        bad = {k for k in a if a[k].split(',,npm notice')[0].split('| [')[0] != b.get(k, '').split(',,npm notice')[0].split('| [')[0]} - {'repo'}
        for k in bad:
            hb[k][m] += 1
        if bad:
            sec[m] += 1
print('| class |', ' | '.join(modes), '| examples |')
for k in sorted(c, key=lambda k: -sum(c[k].values())):
    print('|', k, '|', ' | '.join(str(c[k][m]) for m in modes), '|', ', '.join(sorted(set(ex[k]))[:4]), '|')
print('runs', dict(n), 'changed outside of the workspace', dict(out), 'with a home: warning', dict(named), 'check of the user different', dict(sec))
for k in sorted(hb, key=lambda k: -sum(hb[k].values())):
    print('  check', k, dict(hb[k]))
print('conclusions against GitHub: run 1, run 2 (jobs that differ)')
import glob  # noqa: E402
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
T = collections.Counter(); D = []
for m in modes:
    for fx in sorted(os.listdir(W)):
        if not fx.startswith(pre):
            continue
        g = next((p for p in (os.path.join(os.environ['LO_WORK'], 'gh', fx + '.json'), os.path.join(ROOT, 'out', fx, 'gh.json')) if os.path.exists(p)), None)
        try:
            gj = json.load(open(g))['jobs']; r = [json.load(open(os.path.join(W, fx, f'{m}.r{n}.json')))['jobs'] for n in (1, 2)]
        except (OSError, ValueError, TypeError):
            continue
        for j, x in gj.items():
            y = [(q.get(j) or {}).get('conclusion') for q in r]
            T[m, 'jobs'] += 1
            T[m, 'run 1 differs'] += y[0] != x['conclusion']; T[m, 'run 2 differs'] += y[1] != x['conclusion']
            if y[0] == x['conclusion'] != y[1]:
                T[m, 'only run 2 differs'] += 1; D.append((m, fx, j, x['conclusion'], y[1], ((r[1].get(j) or {}).get('tail') or '')[-170:].replace('\n', '|')))
print(dict(T))
for d in D:
    print('  second run', *d)
