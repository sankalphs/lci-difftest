"""Syntax jitter: operator chains without parentheses, blanks and line breaks between tokens, keyword and context case, odd property names. syn.py <seed> <n>"""
import json, os, random, re, sys, gen, cmp
r = random.Random(int(sys.argv[1])); n = int(sys.argv[2]); g = gen.G(int(sys.argv[1]) + 1, uni=False, hf=False)
ATOM = ['1', '0', '2', "'a'", "'A'", "''", "'1'", "'0'", 'true', 'false', 'null', 'env.E_S', 'env.E_N', 'matrix.n', 'matrix.t', 'matrix.fl', 'matrix.nul', 'inputs.n', 'inputs.off', "'b'", '1.5', '-1', 'NaN', 'matrix.o', 'matrix.l', 'steps.st.outputs.n', 'matrix.l[0]', "matrix.o['x-y']", 'matrix.o.x-y', 'matrix.o.B.c[1]', 'needs.src.outputs.a-b', "contains('ab', 'B')", "format('{0}', 1)", "join(matrix.l, '-')", "'it''s'", "''''", "'}}'", "'a || b'", "'('", 'github.event_name', 'strategy.job-total', 'strategy.fail-fast', 'needs.*.result', 'matrix.o.true', 'env.null', 'matrix.o.NaN', '0x1F', '+1', '.5', 'Infinity', 'GITHUB.EVENT_NAME', 'Matrix.N', 'ENV.E_S', 'needs.SRC.OUTPUTS.N']
TOKRE = re.compile(r"'(?:[^']|'')*'|&&|\|\||==|!=|<=|>=|[<>!()\[\],.*]|[^\s'&|=<>!()\[\],.*]+")
def chain():
    k = r.randint(2, 6); s = ''
    for i in range(k):
        a = r.choice(ATOM) if r.random() < .85 else '(' + chain2() + ')'
        s += ('' if i == 0 else r.choice(['==', '!=', '<', '>', '<=', '>=', '&&', '||', '&&', '||'])) + r.choice(['', '', '', '!', '!!']) + a
        if i < k - 1: s += r.choice(['', ' '])
    return s
def chain2(): return r.choice(ATOM) + r.choice([' == ', ' && ', ' || ', ' < ', ' != ']) + r.choice(ATOM)
def jitter(e, p=.2):
    out = []; nums = re.compile(r'[+-]?[\d.]')
    ts = TOKRE.findall(e); s = ''
    for i, t in enumerate(ts):
        if i and ts[i - 1][-1].isalnum() and t[0].isalnum(): s += ' '
        elif i and r.random() < p and not (t == '.' and ts[i - 1][0].isdigit() or ts[i - 1] == '.' and t[0].isdigit()): s += r.choice([' ', '  ', '\n', '\t', '\r\n', ' \n '])
        s += t
    return s
cs = []
while len(cs) < n:
    m = r.random(); e = chain() if m < .55 else jitter(chain()) if m < .7 else jitter(g.top(), .15)
    if len(e) < 250: cs.append({'id': 'S%d' % len(cs), 'e': e})
if __name__ == '__main__':
    ds = cmp.diffs(cs); x = os.environ.get('SKIP'); ds = [d for d in ds if not x or not re.search(x, d[0]['e'] + ' lci=' + d[1]['v'] + ' js=' + d[2]['v'], re.S)]
    res = cmp.run(cs[:3000]); print(len(cs), 'cases', len(ds), 'diffs', 'ok of 3000:', sum(not v.get('err') for v in res['js'].values()))
    for c, a, b in sorted(ds, key=lambda t: len(t[0]['e']))[:int(os.environ.get('SHOW', 40))]: print(repr(c['e']), '\n   lci', repr(a['v'][:120]), a.get('err', '')[-150:], '\n   js ', repr(b['v'][:120]), b.get('err', '')[:120])
