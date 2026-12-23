"""NU: pn_cmp.py with more known differences taken out.   python3 findings/nu_cmp.py <fixture>... [-v]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pn_cmp as P
P.HIDE = re.compile(P.HIDE.pattern + r'|^(Initialize containers|Stop containers|Post Run actions/(checkout|cache)@v\d|Run actions/(checkout|cache)@v\d \(post\))$')
js0, norm0, side0 = P.js, P.norm, P.lci_side


def js(v):
    v = re.sub(r'(RUNID|nu-\d-\d+)-\d+', 'RUNID-CHK', v)
    v = re.sub(r'"[0-9a-f]{32}": \{ "outputs": \{\}, "outcome": "success", "conclusion": "success" \},? ?', '', v)      # nu1: Initialize containers
    v = re.sub(r', "cache-matched-key": ""|"cache-matched-key": "", ', '', v)
    v = re.sub(r'(?<="outcome": )""', '""', v)
    return js0(v)


def norm(n):
    n = norm0(n)
    n = re.sub(r'^(Run echo "DIFF::cx.always=)\w*"', r'\1"', n)      # KNOWN pk1
    return n


def lci_side(w):
    r, d = side0(w)
    for k in [k for k, v in r.items() if not v['steps'] and not v['why'].startswith('skip:') and any(q != k and q.startswith(k.rstrip() + ' ') for q in r)]:
        del r[k]      # the row of a caller
    return r, d


P.js, P.norm, P.lci_side = js, norm, lci_side
if __name__ == '__main__':
    for fx in [a for a in sys.argv[1:] if a != '-v']:
        P.main(fx, '-v' in sys.argv)
