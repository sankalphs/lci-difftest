"""MB: compare one fixture per workflow: run conclusion, job results, step results, markers. python3 findings/mb_cmp.py <fixture> [linux file]"""
import json, os, re, sys, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = re.compile(r'^(Set up job|Complete job|Post .*|.* \(post\)|Set up runner|Initialize containers|Stop containers)$')
IGN = set()


def conc(js):
    c = {j['conclusion'] for j in js}
    return next((x for x in ('failure', 'cancelled', 'success') if x in c), 'skipped')


def main(fx, lf='linux.json'):
    d = os.path.join(R, 'out', fx); g = json.load(open(d + '/gh.json')); l = json.load(open(lf if '/' in lf else os.path.join(d, lf)))
    print('==', fx, 'exit', l['exit'], l['seconds'], 'gaps', l['gaps'], 'err', (l['error'] or {}).get('code') if isinstance(l['error'], dict) else l['error'])
    by = collections.defaultdict(lambda: ({}, {}))
    for i, s in enumerate((g, l)):
        for k, v in s['jobs'].items():
            a, b = k.split('/', 1); by[a][i][b.strip()] = v
    for r in sorted(g['runs'], key=lambda r: r['path']):
        wf = os.path.basename(r['path']); G, L = by[wf]; o = []
        c = conc(L.values())
        if c != r['conclusion']: o.append(f"RUN GitHub={r['conclusion']} lci={c}(derived)")
        for k in sorted(set(G) | set(L)):
            a, b = G.get(k), L.get(k)
            if not a or not b: o.append(f"{k}: only {'GitHub ' + a['conclusion'] if a else 'lci ' + b['conclusion'] + ' ' + b['reason']}"); continue
            if a['conclusion'] != b['conclusion']: o.append(f"{k}: GitHub={a['conclusion']} lci={b['conclusion']} {b['reason']} {b.get('error', '')}")
            x = [s[1] for s in a['steps'] if not SK.match(s[0])]; y = [s[1] for s in b['steps'] if not SK.match(s[0] or '')]
            if x != y and not (a['conclusion'] == b['conclusion'] == 'cancelled' and (not x or not y or set(x) | set(y) == {'cancelled'})): o.append(f'{k}: steps\n      G {x}\n      L {y}')
            for m in sorted(set(a['markers']) | set(b['markers'])):
                p, q = a['markers'].get(m), b['markers'].get(m)
                if p != q:
                    if m == 'needs' and p and q:
                        p, q = json.loads(p), json.loads(q)
                        for n in p:
                            if p[n] != q.get(n): o.append(f'{k} needs.{n}: G {json.dumps(p[n])} L {json.dumps(q.get(n))}')
                    else: o.append(f'{k} {m}: G {p!r} L {q!r}')
        print(('DIFF ' if o else 'ok   ') + wf, r['conclusion'], r['url']); [print('    ' + x) for x in o]


if __name__ == '__main__': main(*sys.argv[1:])
