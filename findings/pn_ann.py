"""Annotations that differ in a fixture, grouped (GitHub API against lci result.json).  python3 findings/pn_ann.py <fixture>"""
import collections, json, os, re, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import o_annot_cmp as O, pn_cmp as C
O.NOISE = re.compile(r"^(The template is not valid|Encountered an error when evaluating display name|An error occurred trying to start process|Can't find 'action.yml'|Node.js 20|The step failed and an error occurred when|Process completed with)") if '-v' not in sys.argv else re.compile(r'^\b$')      # filed
fx = sys.argv[1]
d = os.path.join(C.ROOT, 'out', fx)
g, l, cnt = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json')), json.load(open(d + '/counts.json'))
L, raw = C.lci_side(l['work'])
la = O.lci_ann(raw)
la = {k: [x for x in v if not O.NOISE.match(x[1])] for k, v in la.items()}
T = collections.defaultdict(list)
for k, j in g['jobs'].items():
    jid = j['url'].split('/')[-1]
    if jid not in cnt or k not in L or int(cnt[jid]) == L[k]['ann']:
        continue
    a, b = [x[:2] for x in O.gh_ann(jid)], [x[:2] for x in la.get(k, [])]
    ca, cb = collections.Counter(a), collections.Counter(b)
    for x in (ca - cb).elements():
        T[('only GitHub', x[0], re.sub(r'\d+', 'N', x[1])[:260])].append(k)
    for x in (cb - ca).elements():
        T[('only lci', x[0], re.sub(r'\d+', 'N', x[1])[:260])].append(k)
for t, ks in sorted(T.items(), key=lambda q: -len(q[1])):
    print(len(ks), t, ks[:3], g['jobs'][ks[0]]['url'].split('actions/')[-1])
