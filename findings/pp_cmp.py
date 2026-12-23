#!/usr/bin/env python3
"""Compare a fixture with GitHub after taking paths, times and addresses out: pp_cmp.py <fixture> [linux json name] [-v]

Compares job conclusions, step conclusions, DIFF markers and annotations (needs out/<fixture>/gh.json and <name>.json of harness/local.py).
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import o_annot_cmp as O

n = sys.argv[1]
name = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2][0] != '-' else 'linux'
d = os.path.join(os.path.dirname(HERE), 'out', n)
g, l = json.load(open(d + '/gh.json')), json.load(open('%s/%s.json' % (d, name)))
print('##', n, name, [r['url'] for r in g['runs']], 'lci exit', l['exit'], l['seconds'], l['error'] or '', l['gaps'] or '')
runs = sorted(glob.glob(l['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
full = json.load(open(runs[-1])) if runs else {}
la = O.lci_ann(full)
WS = [r'/home/runner/work/lci-difftest/lci-difftest', re.escape(l['work']), r'/tmp/[^ ]*lci-slots/[0-9a-f]+/w/[^/ :]+', r'/tmp/[^ ]*lci-ws-[^/ :]+(/w/[^/ :]+)?']
SUB = [(re.compile('|'.join(WS)), 'WS'), (re.compile(r'/(home/runner/work/_temp|tmp/[^ ]*lci-temp-\d+)'), 'RT'),
       (re.compile(r'\d+(\.\d+)?(<c[\d;]*>)? ?(ms|s|m|seconds)\b'), 'T'), (re.compile(r'\d\d:\d\d(:\d\d)?(\.\d+)?'), 'T'), (re.compile(r'\d+(\.\d+)?%'), 'P%'),
       (re.compile(r'0x[0-9a-f]+'), '0x'), (re.compile(r'goroutine \d+'), 'goroutine'), (re.compile(r'(duration(_ms)?"?:? |T\.)[\dT.]+Z?'), 'DUR'),
       (re.compile(r'\d{4}-\d\d-\d\d'), 'DATE'), (re.compile(r'─+'), '─')]


def norm(s):
    if isinstance(s, str):
        for r, t in SUB:
            s = r.sub(t, s)
    return s


for k in sorted(set(g['jobs']) | set(l['jobs'])):
    a, b = g['jobs'].get(k), l['jobs'].get(k)
    if not a or not b:
        print('- job', k, 'only on', 'GitHub' if a else 'lci', (a or b)['conclusion']); continue
    out = []
    if a['conclusion'] != b['conclusion']:
        out.append('conclusion %s / %s' % (a['conclusion'], b['conclusion']))
    A = [(s[0], s[1]) for s in a['steps'] if not re.match(r'(Set up|Complete) job|Post ', s[0] or '')]
    B = [(s[0], s[1]) for s in b['steps'] if not re.match(r'Post ', s[0] or '')]
    if [x[1] for x in A] != [x[1] for x in B]:
        out.append('steps %s / %s' % (A, B))
    for m in sorted(set(a['markers']) | set(b['markers'])):
        x, y = norm(a['markers'].get(m)), norm(b['markers'].get(m))
        if x != y:
            out.append('%s\n      G %s\n      L %s' % (m, x, y))
    NO = re.compile(r'^(Process completed with exit code|Node.js \d+ (is|actions))')
    ga = [tuple(map(norm, x)) for x in O.gh_ann(a['url'].split('/')[-1]) if not NO.match(x[1])] if a['conclusion'] != 'skipped' else []
    ll = [tuple(map(norm, x if x[3] else x[:4] + (0, 0, 0, 0))) for x in la.get(k, []) if not NO.match(x[1])]
    extra = list(ll)
    for x in ga:
        if x in extra:
            extra.remove(x)
        else:
            out.append('annotation only GitHub ' + repr(x)[:300])
    out += ['annotation only lci ' + repr(x)[:300] for x in extra]
    print('-', k, a['conclusion'], len(a['markers']), 'markers', len(ga), 'ann', 'MATCH' if not out else '')
    for o in out[:None if '-v' in sys.argv else 40]:
        print('   ', o if '-v' in sys.argv else '\n'.join(q[:260] for q in o.split('\n')))
