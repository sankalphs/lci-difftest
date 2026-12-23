#!/usr/bin/env python3
"""nd_ann.py <fixture>... [-l]: annotations of run A (mode I, nd_run.py) against GitHub; -l also compares the output lines of each job (as sets, paths and numbers normalized)."""
import glob, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, '..', 'harness')]
import o_annot_cmp as O, difftest as D
NOISE = re.compile(r'^(Process completed with exit code|Node.js \d+ (is|actions))'); O.NOISE = NOISE
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ')
short = lambda x: repr(tuple(v[:140] if isinstance(v, str) else v for v in x))


def norm(l):
    l = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]', '', l.rstrip())
    l = re.sub(r'^::(group|error|warning|notice|debug|endgroup)( [^:]*)?::', lambda m: '##[%s]' % m.group(1), l)
    l = re.sub(r'/(tmp|home|opt|root)/[^\s\'",:;)]*', 'P', l)
    return re.sub(r'[0-9a-f]{7,}|\d+(\.\d+)*', 'N', l).strip()


for n in [a for a in sys.argv[1:] if a != '-l']:
    g = json.load(open(D.out_dir(n) + '/gh.json')); r = json.load(open(D.out_dir(n) + '/nd-I.json'))['A']
    la = O.lci_ann(json.load(open(r['log_dir'] + '/result.json')))
    print('##', n)
    for k, j in sorted(g['jobs'].items()):
        if j['conclusion'] == 'skipped':
            continue
        jid = j['url'].split('/')[-1]; ga = O.gh_ann(jid)
        ll = [x if x[3] else x[:4] + (0, 0, 0, 0) for x in la.get(k, []) if not NOISE.match(x[1])]
        extra, miss = list(ll), []
        for x in ga:
            extra.remove(x) if x in extra else miss.append(x)
        if miss or extra:
            print('- ann', k, len(ga), len(ll))
            for x in miss: print('   only GitHub', short(x))
            for x in extra: print('   only lci   ', short(x))
        if '-l' in sys.argv:
            G = [norm(TS.sub('', x)) for x in open(glob.glob(D.out_dir(n) + '/gh-%s.log' % jid)[0], errors='replace')]
            A = []
            for s in (r['jobs'].get(k) or {'steps': []})['steps']:
                p = os.path.join(r['log_dir'], s[2] or '-')
                if os.path.isfile(p): A += [norm(x) for x in open(p, errors='replace')]
            sg, sa = set(G), set(A)
            a = [x for x in dict.fromkeys(A) if x not in sg and x]; b = [x for x in dict.fromkeys(G) if x not in sa and x]
            print('- log', k, 'only lci %d, only GitHub %d' % (len(a), len(b)))
            for x in a[:12]: print('   L', x[:170])
            if '-g' in os.environ.get('ND', ''):
                for x in b[:60]: print('   G', x[:170])
