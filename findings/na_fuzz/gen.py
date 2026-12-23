"""Seeded generator of typed random expressions over the context of ctx.py. gen.py <seed> <n> [server] -> JSON lines {id,e}"""
import json, random, sys
import ctx
def q(s): return "'" + s.replace("'", "''") + "'"
class G:
    def __init__(s, seed, server=False, uni=True, hf=True):
        s.r = random.Random(seed); s.server = server; s.uni = uni; s.hf = hf and not server
    def c(s, *a): return s.r.choice(a)
    STR = ['', ' ', 'abc', 'ABC', 'a', 'b', '1', '1.5', '01', '0x1F', '0o17', '1e3', '1E+3', '+1', '-1', '.5', '5.', 'true', 'True', 'false', 'null', 'Object', 'Array', 'NaN', 'Infinity', '-Infinity',
           '2024-01-02', '2024-01-02T03:04:05Z', '1.10', '1.9', 'v1.2.3', 'refs/heads/main', 'Linux', ' 7 ', '\t', 'it\'s', '{0}', '{{', 'a,b', 'z', 'Z', '_', '[', '1,5', '1_0', 'k', 'x-y', '31']
    UNI = ['straße', 'STRASSE', 'STRAßE', 'İ', 'i', 'ı', 'I', 'é', 'e\u0301', 'É', 'ǆ', 'ǅ', 'Σ', 'ς', 'σ', '\u212a', 'k', 'ÿ', 'Ÿ', '😀', '\ufb01', '\u00a0', '\u3000', '\u00b5', '\u03bc', 'Ꮳ', 'ꭳ', '\U00010400', '\U00010428', '\uffff']
    NUM = ['0', '1', '2', '3', '5', '-1', '-0', '0.0', '1.0', '1.5', '2.5', '0.1', '1e3', '0x1F', '0o17', '31', '1e21', '1e15', '1e14', '1e-5', '100000', '123456789012345', '1234567890123456', '0.30000000000000004', '4294967295', '2147483648', '-1.50', '.5', '5.', '1E3', 'NaN', 'Infinity', '7', '1.1']
    KEYS = ['a', 'b', 'A', 'B', 'k', 'K', 'id', 'Name', 'name', 'x-y', 'os', 'n', '1', '', 'A b', 'result', 'outputs', 'length', 'true', 'deep', 'z']
    JV = ['1', '0', '-0', '-0.0', '1.0', '1.50', '1e3', '1E-7', '1e21', '12345678901234567890', '9007199254740993', '0.1', 'null', 'true', 'false', '""', '"a"', '"A"', '"1"', '"\\u0041"', '"\\ud83d\\ude00"', '"\\n"', '"x y"', '[]', '{}', '"true"', '" "', '5e-324', '"\\/"', '"<&>"']
    def jtext(s, d=2):
        k = s.r.random()
        if d == 0 or k < .35: return s.c(*s.JV)
        w = s.c('', '', '', ' ')
        if k < .65: return '[' + w + (',' + w).join(s.jtext(d - 1) for _ in range(s.r.randint(0, 3))) + w + ']'
        ks = [s.c(*s.KEYS) for _ in range(s.r.randint(0, 3))]
        return '{' + w + (',' + w).join(json.dumps(k2) + ':' + w + s.jtext(d - 1) for k2 in ks) + w + '}'
    def jobj(s, d=2):
        ks = [s.c(*s.KEYS) for _ in range(s.r.randint(1, 4))]; return '{' + ','.join(json.dumps(k) + ':' + s.jtext(d) for k in ks) + '}'
    def jarr(s, d=2): return '[' + ','.join(s.jtext(d) for _ in range(s.r.randint(1, 4))) + ']'
    def lit(s):
        if s.uni and s.r.random() < .12: return q(s.c('', '', 'a') + s.c(*s.UNI))
        return q(s.c(*s.STR))
    def path(s, base, d):  # random access on a base
        o = base
        for _ in range(s.r.randint(0, 3)):
            k = s.r.random()
            if k < .35:
                n = s.c('a', 'b', 'k', 'B', 'id', 'name', 'x-y', 'os', 'n', 'deep', 'length', 'outputs', 'A', 'true', 'null'); o += '.' + n
            elif k < .55: o += '[' + q(s.c(*s.KEYS)) + ']'
            elif k < .72: o += '[' + s.c('0', '1', '2', '-1', '1.7', '9', 'true', 'null', "'0'", "'1'") + ']'
            elif k < .78 and d > 0: o += '[' + s.any(d - 1) + ']'
            else: o += s.c('.*', '.*', '[*]')
        return o
    def cfn(s, n): return n if s.r.random() < .9 else s.c(n.lower(), n.upper())
    CTX_S = ['env.E_S', 'env.E_N', 'env.E_F', 'env.E_T', 'env.E_EMPTY', 'env.E_SP', 'env.E_HEX', 'env.E_DATE', 'env.E_U', 'env.e_low', 'env.E_Q', 'env.NOPE', "env['E_S']", 'matrix.s', 'matrix.ver', 'matrix.e',
             'steps.st.outputs.n', "steps.st.outputs['a.b']", "steps.st.outputs['x y']", "steps.st.outputs['1']", 'steps.st.outputs[1]', 'steps.st.outputs[true]', 'steps.st.outputs.up', 'steps.st.outcome', 'steps.f.outcome', 'steps.f.conclusion', "steps['ZZ-3'].conclusion", 'steps.nope.outputs.x',
             'job.status', 'runner.os', 'runner.arch']
    CTX_S2 = ['needs.src.outputs.a-b', 'needs.src.outputs.A_B', 'needs.src.outputs.a_b', 'needs.src.outputs.n', 'needs.src.outputs.empty', 'needs.src.outputs.ver', 'needs.src.result', 'needs.sk.result', 'needs.sk.outputs.x',
              'inputs.is', 'inputs.blank', 'vars.NOPE', 'github.event_name', 'github.ref_type', 'github.repository_owner', 'github.event.repository.name', 'github.event.nope', 'github.head_ref']
    def ctxs(s): return s.c(*(s.CTX_S2 if s.server else s.CTX_S + s.CTX_S2))
    def str(s, d):
        k = s.r.random()
        if d <= 0 or k < .22: return s.lit()
        if k < .42: return s.ctxs()
        if k < .55:
            n = s.r.randint(0, 3); t = ''.join(s.c('{%d}' % s.r.randint(0, max(n - 1, 0)) if n else '', 'x', ' ', '{{', '}}', '-', 'é', "'") for _ in range(s.r.randint(1, 5)))
            return s.cfn('format') + '(' + ', '.join([q(t) if s.r.random() < .93 else s.str(d - 1)] + [s.any(d - 1) for _ in range(n)]) + ')'
        if k < .67: return s.cfn('join') + '(' + s.arr(d - 1) + s.c('', ', ' + s.lit(), ', ' + s.any(d - 1)) + ')'
        if k < .79: return s.cfn('toJSON') + '(' + s.any(d - 1) + ')'
        if k < .85 and s.hf: return s.c('hashFiles(' + q('h.txt') + ')', 'hashFiles(' + q('nope') + ')', 'hashFiles(' + q('nope') + ')', 'hashFiles(' + s.c('format(' + q('{0}.txt') + ', ' + q('h') + ')', q('h.*'), q('nope*') + ', ' + q('x')) + ')')
        return s.gen(d, s.str)
    def num(s, d):
        k = s.r.random()
        if d <= 0 or k < .45: return s.c(*[x for x in s.NUM])
        if k < .7: return s.c('inputs.n', *([] if s.server else ['matrix.n', 'matrix.f', 'matrix.z']), 'strategy.job-index' if not s.server else '1', 'github.event.nope')
        if k < .85: return s.cfn('fromJSON') + '(' + q(s.c(*[x for x in s.JV if x[0] in '-0123456789'])) + ')'
        return s.gen(d, s.num)
    def bool(s, d):
        k = s.r.random()
        if d <= 0 or k < .12: return s.c('true', 'false')
        if k < .2: return s.c('inputs.ib', 'inputs.off', 'github.event.deleted', 'github.event.repository.private', *([] if s.server else ['matrix.t', 'matrix.fl']))
        if k < .5:
            op = s.c('==', '==', '!=', '<', '<=', '>', '>='); t = s.c(s.str, s.num, s.any)
            return '%s %s %s' % (s.wrap(t, d - 1), op, s.wrap(t if s.r.random() < .7 else s.any, d - 1))
        if k < .75:
            f = s.c('contains', 'contains', 'startsWith', 'endsWith'); return s.cfn(f) + '(' + (s.arr if f == 'contains' and s.r.random() < .6 else s.str)(d - 1) + ', ' + s.c(s.str, s.any)(d - 1) + ')'
        if k < .87: return '!' + s.wrap(s.any, d - 1)
        return s.gen(d, s.bool)
    def obj(s, d):
        k = s.r.random()
        if d <= 0 or k < .45: return s.cfn('fromJSON') + '(' + q(s.jobj()) + ')'
        if k < .6: return s.c('fromJSON(needs.src.outputs.json)', 'github.event.repository', 'inputs', 'needs.src', 'needs', *([] if s.server else ['fromJSON(env.E_J)', 'matrix.o', 'matrix', 'steps.st.outputs', 'steps.st', 'steps', 'strategy', 'job', "matrix['o'].B", 'env']))
        if k < .7: return s.cfn('fromJSON') + '(' + s.cfn('toJSON') + '(' + s.obj(d - 1) + '))'
        if k < .8: return s.cfn('fromJSON') + '(format(' + q('{{"a":{0},"K":"{1}"}}') + ', ' + s.c(s.c('1', '-1', '1.5', '0x1F', '1e21', 'inputs.n', 'true'), 'toJSON(' + s.any(d - 1) + ')') + ', ' + q(s.c('', 'a', 'A b', '1', 'é')) + '))'
        return s.gen(d, s.obj)
    def arr(s, d):
        k = s.r.random()
        if d <= 0 or k < .35: return s.cfn('fromJSON') + '(' + q(s.jarr()) + ')'
        if k < .5: return s.c('github.event.repository.topics', 'fromJSON(needs.src.outputs.json).os', 'fromJSON(needs.src.outputs.json).n.deep', 'fromJSON(needs.src.outputs.json).n.deep.*.name', 'needs.*.result', 'needs.*.outputs.n', *([] if s.server else ['matrix.l', 'matrix.o.B.c', 'fromJSON(env.E_L)', 'steps.*.outcome', 'steps.*.outputs.n', 'fromJSON(steps.st.outputs.J)']))
        if k < .85: return s.path(s.wrapg(s.obj, d - 1), d - 1) + s.c('.*', '[*]', '', '.*.name', '.*.k')
        return s.gen(d, s.arr)
    def wrapg(s, f, d):
        x = f(d); return x if x[-1] in ')]' and x[0].isalpha() and not any(o in x for o in ('&&', '||', '==', '!=', '<', '>')) or x.replace('.', '').replace('_', '').isalnum() and x[0].isalpha() else '(' + x + ')'
    def wrap(s, f, d):
        x = f(d); return '(' + x + ')' if any(o in x for o in ('&&', '||', '==', '!=', '<', '>', '!')) or s.r.random() < .05 else x
    def gen(s, d, f):
        k = s.r.random()
        if k < .3: return s.wrap(s.any if s.r.random() < .5 else s.bool, d - 1) + ' && ' + s.wrap(f, d - 1) + ('' if s.r.random() < .4 else ' || ' + s.wrap(f, d - 1))
        if k < .5: return s.wrap(f, d - 1) + s.c(' || ', ' && ') + s.wrap(f, d - 1)
        if k < .7: return 'case(' + s.bool(d - 1) + ', ' + f(d - 1) + ', ' + (s.bool(d - 1) + ', ' + f(d - 1) + ', ' if s.r.random() < .3 else '') + f(d - 1) + ')'
        return s.path(s.wrapg(s.obj if s.r.random() < .6 else s.arr, d - 1), d - 1)
    def any(s, d): return s.r.choices([s.str, s.num, s.bool, s.obj, s.arr, lambda d: s.c('null', 'github.event.nope')], [30, 15, 20, 14, 14, 4])[0](d)
    def top(s):
        d = s.r.choices([1, 2, 3, 4], [2, 4, 4, 1])[0]; return s.any(d)
def cases(seed, n, server=False, **kw):
    g = G(seed, server, **kw); seen = set(); out = []
    while len(out) < n:
        e = g.top()
        if e in seen or len(e) > 400: continue
        seen.add(e); out.append({'id': 'X%05d' % len(out), 'e': e})
    return out
if __name__ == '__main__':
    for c in cases(int(sys.argv[1]), int(sys.argv[2]), 'server' in sys.argv): print(json.dumps(c, ensure_ascii=False))
