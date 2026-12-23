#!/usr/bin/env python3
"""NO: compare what the tools of a real project print, GitHub job log against lci step logs. Usage: logcmp.py [-a] <fixture>...
Only result lines (tests, coverage, versions, warnings, errors); -a: all lines. Times, paths, hashes and colours are normalised."""
import json, os, re, sys, collections, glob
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O = R + '/out/'
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?'); ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
KEY = re.compile(r'(?i)^(ok|fail|pass|---|===|\?|not ok|# (tests|pass|fail|skip|todo|cancel))|\b(passed|failed|failures?|skipped|xfailed|deselected|errors?|warnings?|coverage|collected|test result|total|added \d+ packages?|go version|python \d|using|selected|installed|not found|deprecated|success|statements|assertions?)\b')
def norm(l, ws):
    l = ANSI.sub('', l).rstrip()
    for w in ws: l = l.replace(w, 'WS')
    l = re.sub(r'/home/runner/work/_temp|/[^ :"\']*/(tmp|_temp|lci-[a-z]+)/[^ :"\']*', 'TMP', l); l = re.sub(r'/(tmp|home|opt|root)/[^ :"\',)]*', 'PATH', l)
    l = re.sub(r'\b[0-9a-f]{7,64}\b', 'HEX', l); l = re.sub(r'\b\d+(\.\d+)?\s?(ns|µs|us|ms|seconds?|secs?|s|m|KB|MB|kB|KiB|MiB|GiB|B)\b', 'T', l); l = re.sub(r'\d\d:\d\d(:\d\d)?([.,]\d+)?', 'HH', l)
    l = re.sub(r'\d+\.\d\d+(?=\))', 'T', l)
    return re.sub(r'\s+', ' ', l).strip()
def gh(path):
    out, grp = [], False
    for l in open(path, encoding='utf-8', errors='replace'):
        l = TS.sub('', l.rstrip('\r\n'))
        if l.startswith('##[group]Run '): grp = True; continue
        if l.startswith('##[endgroup]'): grp = False; continue
        if grp or l.startswith(('##[group]', '[command]')): continue
        out.append(l)
    return out
NOISE = re.compile(r"^hint:|DeprecationWarning|trace-deprecation|is deprecated\. The following actions|^Setup (go|node|python) |^Successfully set up|^go version|Added matchers|using the local|^lci: |^remote: |^Cache (not found|hit)|^Node.js \d+ is deprecated|^(fuzz|elapsed)|^added \d+ pack")
A = '-a' in sys.argv
for fx in [a for a in sys.argv[1:] if a[0] != '-']:
    g = json.load(open(O + fx + '/gh.json')); l = json.load(open(O + fx + '/linux.json')); rs = sorted(glob.glob(l['work'] + '/.git/lci/runs/*/result.json'))
    r = json.load(open(rs[int(os.environ.get('RUN', '0'))])); d = os.path.dirname(rs[int(os.environ.get('RUN', '0'))]); L = {}
    for j in r.get('jobs', []):
        for leg in j.get('legs') or []:
            t = []
            for s in leg.get('steps') or []:
                p = os.path.join(d, s.get('log') or '')
                if s.get('log') and os.path.isfile(p): t += open(p, encoding='utf-8', errors='replace').read().split('\n')
            L[j['key'].split('/')[0] + '/' + leg.get('name', j['id'])] = (t, leg.get('workspace') or leg.get('dir') or '')
    print('#', fx)
    for k, j in sorted(g['jobs'].items()):
        if k not in L: print(' --', k, 'not in lci', j['conclusion']); continue
        a = collections.Counter(norm(x, ['/home/runner/work/lci-difftest/lci-difftest']) for x in gh(f"{O}{fx}/gh-{j['url'].split('/')[-1]}.log"))
        b = collections.Counter(norm(x, [w for w in (L[k][1], l['work']) if w]) for x in L[k][0])
        f = lambda c: {x: n for x, n in c.items() if x and (A or KEY.search(x) and not NOISE.search(x))}
        a, b = f(a), f(b); D = [('G', x, n, b.get(x, 0)) for x, n in a.items() if n != b.get(x, 0)] + [('L', x, n, a.get(x, 0)) for x, n in b.items() if x not in a]
        print(' --', k, f'result lines GitHub {sum(a.values())} lci {sum(b.values())}, different {len(D)}')
        for x in D[:int(os.environ.get('MAX', '14'))]: print('    ', x[0], f'{x[2]}/{x[3]}', x[1][:170])
