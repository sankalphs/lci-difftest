"""Compare GitHub check-run annotations with lci's result.json (Linux rounds).

Usage: DIFFTEST_WORK=<work dir> python3 findings/ph_ann.py <fixture>...   (after harness/linux_host.py all <fixture>)
An annotation without a file is compared without its line and column. The GitHub API lists the newest step first, so order is not compared.
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import o_annot_cmp as O

NOISE = re.compile(r'^(Process completed with exit code|Node.js \d+ (is|actions))')
O.NOISE = NOISE


def short(x):
    return repr(tuple(v[:140] if isinstance(v, str) else v for v in x))


for n in sys.argv[1:]:
    d = os.path.join(os.path.dirname(HERE), 'out', n)
    g, l = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json'))
    runs = sorted(glob.glob(l['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
    la = O.lci_ann(json.load(open(runs[-1])))
    print('##', n, [r['url'] for r in g['runs']])
    for k, j in sorted(g['jobs'].items()):
        if j['conclusion'] == 'skipped':
            continue
        ga = O.gh_ann(j['url'].split('/')[-1])
        ll = [x if x[3] else x[:4] + (0, 0, 0, 0) for x in la.get(k, []) if not NOISE.match(x[1])]
        extra, miss = list(ll), []
        for x in ga:
            extra.remove(x) if x in extra else miss.append(x)
        print('-', k, 'GitHub', len(ga), 'lci', len(ll), '' if miss or extra else 'MATCH')
        for x in miss:
            print('   only GitHub', short(x))
        for x in extra:
            print('   only lci   ', short(x))
