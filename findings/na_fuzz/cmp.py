"""cmp.py <seed> <n> [server]: lci (naeval) against the oracle, in one process each. env NA=<work dir>"""
import json, os, subprocess, sys, hashlib, re
W = os.environ['NA']; D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
import ctx, gen
def norm(v):
    if v[:2] != 'x:': return v
    try: x = json.loads(v[2:], parse_int=float)
    except Exception:
        m = re.sub(r'\+Inf', 'Infinity', v[2:]); return 'x:' + m if m[:4] != 'map[' else 'x:MAP'
    def f(y):
        if isinstance(y, bool) or y is None or isinstance(y, str): return y
        if isinstance(y, float): return '%.15g' % y if y else '0'
        if isinstance(y, list): return [f(z) for z in y]
        return {k: f(z) for k, z in sorted(y.items())}
    return 'x:' + json.dumps(f(x))
def flat(v):  # a value without any order
    return ''.join(sorted(re.sub(r'\s', '', v)))
def run(cs, server=False):
    ctx.main(W); inp = '\n'.join(json.dumps(c) for c in cs) + '\n'; a = ['server'] if server else []
    h = hashlib.sha256(hashlib.sha256(b'na\n').digest()).hexdigest()
    r = {}
    for n, cmd in (('lci', [W + '/naeval', W + '/ctx_lci.json']), ('js', ['node', D + '/oracle.mjs', W + '/ctx_js.json'])):
        p = subprocess.run(cmd + a, input=inp, text=True, capture_output=True, env={**os.environ, 'NANPM': W + '/oracle', 'NAHASH': h})
        if p.returncode: print(n, p.stderr[-2000:]); sys.exit(1)
        r[n] = {x['id']: x for x in map(json.loads, p.stdout.splitlines())}
    return r
def diffs(cs, server=False):
    r = run(cs, server); out = []
    for c in cs:
        a, b = r['lci'][c['id']], r['js'][c['id']]
        if a.get('ms'): print('SLOW', a['ms'], c['e'])
        if bool(a.get('err')) != bool(b.get('err')) or norm(a['v']) != norm(b['v']):
            if 'MAP' in norm(a['v']) or not b.get('err') and flat(a['v']) == flat(b['v']) and not os.environ.get('ORDER'): continue
            out.append((c, a, b))
    return out
if __name__ == '__main__':
    sv = 'server' in sys.argv; cs = gen.cases(int(sys.argv[1]), int(sys.argv[2]), sv, uni='nouni' not in sys.argv); ds = diffs(cs, sv)
    x = os.environ.get('SKIP'); ds = [d for d in ds if not x or not re.search(x, d[0]['e'] + ' lci=' + d[1]['v'] + ' js=' + d[2]['v'], re.S)]; print(len(cs), 'cases', len(ds), 'diffs')
    for c, a, b in sorted(ds, key=lambda t: len(t[0]['e']))[:int(os.environ.get('SHOW', 40))]: print(c['e'], '\n   lci', repr(a['v'][:150]), a.get('err', '')[-160:], '\n   js ', repr(b['v'][:150]), b.get('err', '')[:100])
