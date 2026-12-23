"""Group the disagreements between lci and the oracle of calib.json by message."""
import json, re, collections, sys
from pxlib import *
d = json.load(open(PX + '/calib.json'))
def norm(m):
    m = re.sub(r"w\.yml \(Line: \d+, Col: \d+\): ", '', m or '').split(' | ')[0]
    m = re.sub(r"\(column \d+\)|jobs?\.?\s?\S+ step \d+|position \d+ within.*|'[^']*'|\"[^\"]*\"|\d+", '_', m)
    return m[:140]
for want in ((False, True), (True, False)):
    g = collections.defaultdict(list)
    for k in d['L']:
        l, o = d['L'][k], d['O'][k]
        if (l['ok'], o['ok']) == want and d['T'].get(k) != l['ok']:
            g[norm(l.get('msg') if want[1] else o.get('msg'))].append(k)
    print('=====', 'lci refuses, oracle accepts' if want[1] else 'lci accepts, oracle refuses')
    for m, ks in sorted(g.items(), key=lambda x: -len(x[1])):
        print(len(ks), m, '|', ks[:4])
