"""MN: metamorphic test of lci against lci. A fixture is changed in a way that cannot change what GitHub does, both variants run in lci
and every observable is compared (jobs, legs, results, step rows, ordered DIFF:: lines, annotations, outputs, gaps).
   MNS=<work dir> python3 findings/mn_meta.py <fixture>|<dir> [-t t1,t2,...|all] [-k] [-v]      (LCI=<binary>)
Transformations are the functions T_*; modes (other lci flags or places) are in MODES. -k keeps the variant folders."""
import collections, copy, fcntl, glob, json, os, random, re, shutil, subprocess, sys, time
import yaml
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + '/harness')
import linux_host as L
S = os.environ['MNS']
LCI = os.environ.get('LCI', 'lci')
P = 'zq'                      # prefix of every added or renamed name; removed again before the comparison


# ---------- YAML ----------
class Raw(str):
    """a plain scalar that is no string (number, boolean, null), kept as source text"""


class Y(yaml.SafeLoader):
    pass


class DD(yaml.SafeDumper):
    pass


for c in (Y, DD):
    c.yaml_implicit_resolvers = {}
    c.add_implicit_resolver('tag:yaml.org,2002:bool', re.compile('^(true|false|True|False|TRUE|FALSE)$'), list('tTfF'))
    c.add_implicit_resolver('tag:yaml.org,2002:null', re.compile('^(~|null|Null|NULL|)$'), ['~', 'n', 'N', ''])
    c.add_implicit_resolver('tag:yaml.org,2002:int', re.compile(r'^([-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$'), list('-+0123456789'))
    c.add_implicit_resolver('tag:yaml.org,2002:float', re.compile(r'^([-+]?(\.[0-9]+|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?|[-+]?\.(inf|Inf|INF)|\.(nan|NaN|NAN))$'), list('-+0123456789.'))


def py(n):
    if isinstance(n, yaml.MappingNode):
        return {py(k): py(v) for k, v in n.value}
    if isinstance(n, yaml.SequenceNode):
        return [py(v) for v in n.value]
    return n.value if n.tag == 'tag:yaml.org,2002:str' or n.style else Raw(n.value)


def load(p):
    return py(yaml.compose(open(p, encoding='utf-8'), Loader=Y))


class St:
    """how to write: flow (None/'all'/'leaf'), q (None ' "), block (| or None), anchors, indent, width"""
    def __init__(self, **k):
        self.flow = self.q = self.kq = None
        self.block, self.anchors, self.indent, self.width, self.comments, self.r = '|', False, 2, 10 ** 9, False, random.Random(5)
        self.__dict__.update(k)


def dump(d, st):
    seen = {}

    def node(v, key=False):
        if isinstance(v, dict):
            n = yaml.MappingNode('tag:yaml.org,2002:map', [(node(k, True), node(w)) for k, w in v.items()], flow_style=st.flow == 'all' or not v or (st.flow == 'leaf' and not any(isinstance(w, (dict, list)) or '\n' in w for w in v.values())))
        elif isinstance(v, list):
            n = yaml.SequenceNode('tag:yaml.org,2002:seq', [node(w) for w in v], flow_style=st.flow == 'all' or not v or (st.flow == 'leaf' and not any(isinstance(w, (dict, list)) or '\n' in w for w in v)))
        elif isinstance(v, Raw):
            return yaml.ScalarNode(DD.resolve(DD.__new__(DD), yaml.ScalarNode, str(v), (True, False)) if False else tag(str(v)), str(v))
        else:
            q = st.kq if key else st.q
            if not q and '\n' in v and st.block and not key and st.flow != 'all' and not re.search(r'[ \t]\n|^\s|[ \t]$', v):
                q = st.block
            if not q and tag(v) != 'tag:yaml.org,2002:str':
                q = "'"
            if q == "'" and '\n' in v:
                q = '"'
            return yaml.ScalarNode('tag:yaml.org,2002:str', v, style=q)
        if st.anchors and v:
            k = json.dumps(v)
            if len(k) > 12:
                return seen.setdefault(k, n)
        return n
    t = yaml.serialize(node(d), Dumper=DD, indent=st.indent, width=st.width, allow_unicode=True)
    if st.comments:
        out, blk = [], None
        for ln in t.split('\n'):
            ind = len(ln) - len(ln.lstrip(' '))
            if blk is not None and (not ln.strip() or ind > blk):
                out.append(ln)
                continue
            aft, blk = blk is not None, None
            if ln.strip() and st.r.random() < .6:
                out.append(' ' * st.r.choice([ind, 0] if aft else [ind, 0, 40]) + '# c: "x ${{ y }}" - {a')
            if re.search(r': [|>]\S*$', ln):
                blk = len(re.match(r'[ -]*', ln).group())
            elif ln.strip() and ln.count('"') == 0 and ln.count("'") == 0 and st.r.random() < .5:
                ln += '   # tail ' + "'"
            out.append(ln)
        t = '\n'.join(out)
    return t


_r = yaml.SafeDumper.__mro__


def tag(v):
    for tg, rx in DD.yaml_implicit_resolvers.get(v[:1], []) + DD.yaml_implicit_resolvers.get(None, []):
        if rx.match(v):
            return tg
    return 'tag:yaml.org,2002:str'


# ---------- expressions ----------
def parts(s):
    """'a ${{ x }} b' -> [('t','a '),('x','x'),('t',' b')]; None when the text is no complete template"""
    out, i = [], 0
    while True:
        j = s.find('${{', i)
        if j < 0:
            if s[i:]:
                out.append(('t', s[i:]))
            return out
        if j > i:
            out.append(('t', s[i:j]))
        k, q = j + 3, False
        while k < len(s):
            if s[k] == "'":
                q = not q
            elif not q and s.startswith('}}', k):
                break
            k += 1
        else:
            return None
        out.append(('x', s[j + 3:k].strip()))
        i = k + 2


def lit(s):
    return "'" + s.replace("'", "''") + "'"


FN = re.compile(r'\b(success|failure|cancelled|always)\s*\(', re.I)
TOK = re.compile(r"'(?:[^']|'')*'|[A-Za-z_][\w-]*|[-+]?\.?\d[\w.]*(?:(?<=[eE])[-+]\d+)?|\s+|.", re.S)


def toks(e):
    return TOK.findall(e)


def exmap(s, f):
    p = parts(s)
    if p is None or not any(k == 'x' for k, _ in p):
        return s
    return ''.join(v if k == 't' else '${{ ' + f(v) + ' }}' for k, v in p)


# ---------- walking ----------
def jobs(d):
    return [(k, j) for k, j in (d.get('jobs') or {}).items() if isinstance(j, dict)] if isinstance(d.get('jobs'), dict) else []


def steps(d, ctl=False):
    """all step lists (jobs, or runs.steps of a composite action), members of `parallel:` too"""
    ls = [j['steps'] for _, j in jobs(d) if isinstance(j.get('steps'), list)]
    if isinstance(d.get('runs'), dict) and isinstance(d['runs'].get('steps'), list):
        ls.append(d['runs']['steps'])
    return ls


def flat(l):
    for s in l:
        if isinstance(s, dict):
            yield s
            yield from flat(s.get('parallel') if isinstance(s.get('parallel'), list) else [])


def ifs(d):
    """(owner, is_step, in_action)"""
    for _, j in jobs(d):
        yield j, False
    for l in steps(d):
        for s in flat(l):
            if not {'wait', 'wait-all', 'cancel', 'parallel'} & set(s):
                yield s, True


def fields(d):
    """(dict, key, kind) of every value in which GitHub evaluates ${{ }}"""
    act = 'runs' in d
    if isinstance(d.get('env'), dict):
        for k in d['env']:
            yield d['env'], k, 'env'
    for _, j in jobs(d):
        for k in ('name', 'timeout-minutes', 'continue-on-error'):
            if k in j and not isinstance(j[k], (dict, list)):
                yield j, k, k
        for m, kd in (('env', 'env'), ('outputs', 'outputs'), ('with', 'callwith')):
            if isinstance(j.get(m), dict):
                for k in j[m]:
                    if not isinstance(j[m][k], (dict, list)):
                        yield j[m], k, kd
        if isinstance(j.get('runs-on'), str):
            yield j, 'runs-on', 'runs-on'
        dr = (j.get('defaults') or {}).get('run') if isinstance(j.get('defaults'), dict) else None
        if isinstance(dr, dict):
            for k in dr:
                yield dr, k, 'defaults'
        if isinstance(j.get('strategy'), dict):
            for k in ('fail-fast', 'max-parallel'):
                if k in j['strategy']:
                    yield j['strategy'], k, k
    for l in steps(d):
        for s in flat(l):
            for k in ('name', 'run', 'working-directory') + (() if act else ('timeout-minutes',)) + ('continue-on-error',):
                if k in s and not isinstance(s[k], (dict, list)):
                    yield s, k, k
            for m in ('env', 'with'):
                if isinstance(s.get(m), dict):
                    for k in s[m]:
                        yield s[m], k, m
    if act and isinstance(d.get('outputs'), dict):
        for o in d['outputs'].values():
            if isinstance(o, dict) and isinstance(o.get('value'), str):
                yield o, 'value', 'aoutput'


def strings(d, f):
    """map every string value (not keys)"""
    if isinstance(d, dict):
        return {k: strings(v, f) for k, v in d.items()}
    if isinstance(d, list):
        return [strings(v, f) for v in d]
    return d if isinstance(d, Raw) else f(d)


# ---------- transformations: f(ctx) changes ctx.docs {path: doc} in place, or sets ctx.st ----------
class Ctx:
    def __init__(self, w):
        self.w, self.st, self.files = w, St(), {}
        self.r = random.Random(7)
        self.wf = sorted(glob.glob(w + '/.github/workflows/*.y*ml'))
        self.act = sorted(glob.glob(w + '/.github/actions/**/action.y*ml', recursive=True))
        self.docs = {}
        for p in self.wf + self.act:
            try:
                self.docs[p] = load(p)
            except (yaml.YAMLError, UnicodeDecodeError) as e:
                print('  not loaded', os.path.basename(p), str(e)[:80].replace('\n', ' '))

    def alld(self):
        return list(self.docs.values())

    def wfs(self):
        return [self.docs[p] for p in self.wf if p in self.docs]

    def save(self):
        for p, d in self.docs.items():
            st = self.st
            if st.anchors and 'runs' in d:      # action.yml files cannot have anchors on GitHub
                st = copy.copy(st)
                st.anchors = False
            open(p, 'w', encoding='utf-8', newline='').write(dump(d, st))
        for p, t in self.files.items():
            os.makedirs(os.path.dirname(self.w + '/' + p), exist_ok=True)
            open(self.w + '/' + p, 'w', encoding='utf-8').write(t)


def T_same(c):
    """written again by the same emitter"""


def T_flow(c):
    c.st = St(flow='all')


def T_leaf(c):
    c.st = St(flow='leaf', indent=4)


def T_json(c):
    c.st = St(flow='all', q='"', kq='"')


def T_dq(c):
    c.st = St(q='"', kq='"')


def T_sq(c):
    c.st = St(q="'", kq="'", block='|')


def T_fold(c):
    c.st = St(width=30, block=None)


def T_gt(c):
    c.st = St(block='>')


def T_anchor(c):
    c.st = St(anchors=True)


def T_comment(c):
    c.st = St(comments=True, indent=3)


def shuffled(c, m):
    k = list(m)
    c.r.shuffle(k)
    return {i: m[i] for i in k}


def T_keyorder(c):
    for p, d in c.docs.items():
        for _, j in jobs(d):
            for k in ('env', 'outputs', 'with'):
                if isinstance(j.get(k), dict):
                    j[k] = shuffled(c, j[k])
        for l in steps(d):
            for s in flat(l):
                for k in ('env', 'with'):
                    if isinstance(s.get(k), dict):
                        s[k] = shuffled(c, s[k])
                n = shuffled(c, s)
                s.clear()
                s.update(n)
        for _, j in jobs(d):
            n = shuffled(c, j)
            j.clear()
            j.update(n)
        c.docs[p] = shuffled(c, d)


def T_joborder(c):
    for d in c.wfs():
        if jobs(d):
            d['jobs'] = dict(reversed(list(d['jobs'].items())))


def ren(names, ctxs):
    """rename `<ctx>.<name>` and `<ctx>['name']` in expressions"""
    def f(e):
        t = toks(e)
        for i, x in enumerate(t):
            if x.lower() in ctxs and (i == 0 or t[i - 1] != '.') and i + 2 < len(t):
                if t[i + 1] == '.' and t[i + 2] in names:
                    t[i + 2] = P + t[i + 2]
                elif t[i + 1] == '[' and t[i + 2][:1] == "'" and t[i + 2][1:-1] in names:
                    t[i + 2] = "'" + P + t[i + 2][1:]
        return ''.join(t)
    return f


def every(d, f):
    """apply an expression map to all templates and to `if:`"""
    iff = {id(o) for o, _ in ifs(d) if isinstance(o.get('if'), str) and '${{' not in o['if'] and not isinstance(o['if'], Raw)}

    def go(v):
        if isinstance(v, dict):
            return {k: (f(w) if k == 'if' and id(v) in iff else go(w)) for k, w in v.items()}
        if isinstance(v, list):
            return [go(w) for w in v]
        return v if isinstance(v, Raw) else exmap(v, f)
    n = go(d)
    d.clear()
    d.update(n)


def T_rjob(c):
    for d in c.wfs():
        ks = [k for k, _ in jobs(d)]
        every(d, ren(ks, {'needs', 'jobs'}))
        for _, j in jobs(d):
            n = j.get('needs')
            j['needs'] = [P + x for x in n] if isinstance(n, list) else P + n if n else n
            if n is None:
                del j['needs']
        d['jobs'] = {P + k: j for k, j in d['jobs'].items()}


def T_rstep(c):
    for d in c.alld():
        ks = {s['id'] for l in steps(d) for s in flat(l) if isinstance(s.get('id'), str)}
        every(d, ren(ks, {'steps'}))
        for l in steps(d):
            for s in flat(l):
                if s.get('id'):
                    s['id'] = P + s['id']
                for k in ('wait', 'cancel'):
                    if isinstance(s.get(k), list):
                        s[k] = [P + x if x in ks else x for x in s[k]]
                    elif s.get(k) in ks:
                        s[k] = P + s[k]


def T_rmatrix(c):
    for d in c.wfs():
        for _, j in jobs(d):
            m = (j.get('strategy') or {}).get('matrix') if isinstance(j.get('strategy'), dict) else None
            if not isinstance(m, dict) or any('${{' in json.dumps(m[k]) for k in m if k in ('include', 'exclude')) or 'toJSON(matrix)' in json.dumps(j):
                continue
            rows = [x for k in ('include', 'exclude') if isinstance(m.get(k), list) for x in m[k]]
            ks = {k for k in m if k not in ('include', 'exclude')} | {k for x in rows for k in x}
            j2 = {'jobs': {'x': j}}
            every(j2, ren(ks, {'matrix'}))
            j3 = j2['jobs']['x']
            m = j3['strategy']['matrix']
            j3['strategy']['matrix'] = {(k if k in ('include', 'exclude') else P + k): ([{P + a: b for a, b in x.items()} for x in v] if k in ('include', 'exclude') else v) for k, v in m.items()}
            j.clear()
            j.update(j3)


def ifx(o):
    """(expression, had braces) of a string `if:` that is one expression"""
    v = o.get('if')
    if isinstance(v, Raw) or not isinstance(v, str):
        return None
    if '${{' not in v:
        return v.strip(), False
    p = parts(v.strip())
    return (p[0][1], True) if p and len(p) == 1 and p[0][0] == 'x' else None


def mapif(f):
    def t(c):
        for d in c.alld():
            for o, st in ifs(d):
                e = ifx(o)
                if e and e[0]:
                    o['if'] = f(e[0], st, e[1])
    return t


T_ifwrap = mapif(lambda e, s, b: '${{' + e + '}}')
T_ifbare = mapif(lambda e, s, b: e if not e.startswith('!') and "'" != e[0] else '(' + e + ')')
T_ifnn = mapif(lambda e, s, b: '${{ !(!(' + e + ')) }}')
T_ifand = mapif(lambda e, s, b: '(' + e + ') && true')
T_ifor = mapif(lambda e, s, b: 'false || (' + e + ')')
T_ifcase = mapif(lambda e, s, b: "case(!!(" + e + "), true, false)")
T_iffmt = mapif(lambda e, s, b: "format('{0}', !(" + e + ")) == 'false'")
T_ifrt = mapif(lambda e, s, b: '(' + e + ') && ' + ("steps.zqnope.outcome == ''" if s else "needs.zqnope.result == ''"))
T_iffj = mapif(lambda e, s, b: "fromJSON(format('[{0}]', !!(" + e + ")))[0]")
T_ifcaps = mapif(lambda e, s, b: ''.join(x.upper() if re.fullmatch(r'success|failure|cancelled|always|contains|format|fromjson|tojson|join|startswith|endswith|github|needs|steps|job|runner', x, re.I) else x for x in toks(e)))


def T_ifsuccess(c):
    for d in c.alld():
        for o, st in ifs(d):
            e = ifx(o)
            if 'if' not in o:
                o['if'] = 'success()'
            elif e and e[0] and not FN.search(e[0]):
                o['if'] = 'success() && (' + e[0] + ')'


def T_iftrue(c):
    for d in c.alld():
        for o, st in ifs(d):
            if 'if' not in o:
                o['if'] = c.r.choice([Raw('true'), "github.event_name == 'push'", '${{ true }}', "github.sha != ''"])


def tolit(f, kinds=None, exprs=True):
    """each literal as an expression; a mixed template as one format()"""
    def t(c):
        for d in c.alld():
            for m, k, kd in fields(d):
                v = m[k]
                if kinds and kd not in kinds or isinstance(v, (dict, list)) or v is None or v == '':
                    continue
                if isinstance(v, Raw):
                    if re.fullmatch(r'true|false|0|[1-9]\d{0,8}', v):
                        m[k] = '${{ ' + v + ' }}'
                    continue
                p = parts(v)
                if p is None or (kd == 'run' and len(v) > 15000):
                    continue
                if kd == 'run' and k == 'run' and 'name' not in m and 'runs' not in d:
                    continue      # known: the default name of a step shows the raw expression
                if [q for q, _ in p] == ['t']:
                    m[k] = '${{ ' + f(v) + ' }}'
                elif exprs and [q for q, _ in p] != ['x']:
                    xs = [w for q, w in p if q == 'x']
                    s, n = '', 0
                    for q, w in p:
                        if q == 't':
                            s += w.replace('{', '{{').replace('}', '}}')
                        else:
                            s += '{%d}' % n
                            n += 1
                    if not any(re.search(r'hashfiles', w, re.I) for w in xs):
                        m[k] = '${{ format(' + ', '.join([lit(s)] + xs) + ') }}'
                elif exprs and kd in ('env', 'with', 'outputs', 'name', 'run', 'working-directory', 'aoutput') and p[0][0] == 'x':
                    m[k] = "${{ format('{0}', " + p[0][1] + ') }}'
    return t


NB = {'env', 'with', 'outputs', 'name', 'working-directory', 'runs-on', 'defaults', 'timeout-minutes', 'continue-on-error', 'fail-fast', 'max-parallel', 'callwith', 'aoutput'}
T_lit = tolit(lit, NB)
T_litfmt = tolit(lambda v: "format('{0}', " + lit(v) + ')', NB)
T_litjson = tolit(lambda v: 'fromJSON(' + lit(json.dumps(v, ensure_ascii=False)) + ')', NB)
T_litcase = tolit(lambda v: 'case(true, ' + lit(v) + ", '')", NB)
T_litjoin = tolit(lambda v: 'join(fromJSON(' + lit(json.dumps([v])) + "), '')", NB)
T_litrun = tolit(lit, {'run'})


def T_bracket(c):
    """a.b -> a['b'], outside `*`"""
    def f(e):
        t, out, i = toks(e), [], 0
        while i < len(t):
            if t[i] == '.' and i + 1 < len(t) and re.fullmatch(r'[A-Za-z_][\w-]*', t[i + 1]) and out and (re.fullmatch(r'[A-Za-z_][\w-]*', out[-1]) or out[-1].endswith(("]", ")"))):
                out.append("['" + t[i + 1] + "']")
                i += 2
            else:
                out.append(t[i])
                i += 1
        return ''.join(out)
    for d in c.alld():
        every(d, f)


def T_case(c):
    """context, property and function names in upper case (not below env)"""
    def f(e):
        t = toks(e)
        for i, x in enumerate(t):
            if re.fullmatch(r'[A-Za-z_][\w-]*', x) and x.lower() not in ('true', 'false', 'null', 'env', 'nan', 'infinity') and not (i > 1 and t[i - 1] == '.' and t[i - 2].lower() == 'env'):
                t[i] = x.upper()
        return ''.join(t)
    for d in c.alld():
        every(d, f)


def T_space(c):
    """blanks and newlines between the tokens of an expression"""
    def f(e):
        t = toks(e)
        return '\n  '.join(' '.join(t[i:i + 6]) for i in range(0, len(t), 6)) if re.search(r"^[\w.' =&|()!<>,*\[\]{}-]+$", e) and not re.search(r'[&|=!<>]', ''.join(x for x in t if x[:1] != "'")) else '  ' + e + '\t'
    for d in c.alld():
        every(d, f)


def T_paren(c):
    def f(e):
        return '((' + e + '))'
    for d in c.alld():
        every(d, f)


def T_needs(c):
    for d in c.wfs():
        for _, j in jobs(d):
            n = j.get('needs')
            if isinstance(n, list) and len(n) == 1:
                j['needs'] = n[0]
            elif isinstance(n, list):
                j['needs'] = n[::-1]
            elif n:
                j['needs'] = [n]


def T_runson(c):
    f = [lambda v: [v], lambda v: {'labels': v}, lambda v: {'labels': [v]}, lambda v: '${{ fromJSON(' + lit(json.dumps([v])) + ') }}', lambda v: "${{ github.event_name == 'push' && 'ubuntu-latest' || 'x' }}",
         lambda v: ['${{ ' + lit(v) + ' }}'], lambda v: {'labels': '${{ ' + lit(v) + ' }}'}, lambda v: v.upper()]
    for d in c.wfs():
        for i, (_, j) in enumerate(jobs(d)):
            r = j.get('runs-on')
            if r == ['ubuntu-latest']:
                r = r[0]
            if r == 'ubuntu-latest':
                j['runs-on'] = f[i % len(f)](r)


def T_envdown(c):
    """workflow env -> env of every job"""
    for d in c.wfs():
        if isinstance(d.get('env'), dict) and all(isinstance(j.get('env', {}), dict) for _, j in jobs(d)) and any('runs-on' in j for _, j in jobs(d)):
            e = d.pop('env')
            for _, j in jobs(d):
                if 'uses' not in j:
                    j['env'] = {**e, **j.get('env', {})}


def T_envup(c):
    """a literal env value of one step -> env of the job, when no other place names it"""
    for d in c.wfs():
        for _, j in jobs(d):
            for l in [j.get('steps') or []]:
                for s in flat(l):
                    for k, v in list((s.get('env') or {}).items()) if isinstance(s.get('env'), dict) else []:
                        if '${{' in v or json.dumps(d).count(k) != json.dumps(s).count(k) or not isinstance(j.get('env', {}), dict) or 'toJSON(env)' in json.dumps(j):
                            continue
                        j.setdefault('env', {})[k] = v
                        del s['env'][k]


def T_defdown(c):
    """workflow defaults -> job defaults -> shell and working-directory of each run step"""
    for d in c.wfs():
        dd = (d.pop('defaults', None) or {}).get('run') or {}
        for _, j in jobs(d):
            jd = (j.pop('defaults', None) or {}).get('run') or {}
            if not isinstance(jd, dict):
                j['defaults'] = {'run': jd}
                continue
            for s in flat(j.get('steps') or []):
                if 'run' in s:
                    for k, v in {**dd, **jd}.items():
                        s.setdefault(k, v)


def T_defup(c):
    """shell and working-directory of a job whose run steps all have the same one -> job defaults; bash added everywhere is not the same shell"""
    for d in c.wfs():
        for _, j in jobs(d):
            rs = [s for s in flat(j.get('steps') or []) if 'run' in s]
            for k in ('shell', 'working-directory'):
                vs = {s.get(k) for s in rs}
                if len(vs) == 1 and None not in vs and '${{' not in list(vs)[0] and not j.get('defaults'):
                    j.setdefault('defaults', {}).setdefault('run', {})[k] = vs.pop()
                    for s in rs:
                        del s[k]


NOOP = {'name': P + 'noop', 'run': ':', 'shell': 'sh', 'working-directory': '/'}


def T_noopstep(c):
    for d in c.alld():
        for l in steps(d):
            out = []
            for s in l:
                n = dict(NOOP)
                if 'runs' in d:
                    n['shell'] = 'sh'
                n.update(c.r.choice([{}, {'if': 'always()'}, {'if': Raw('false')}, {'env': {}}, {'id': P + 'n%d' % len(out)} if False else {}]))
                out += [n, s]
            l[:] = out


def T_noopjob(c):
    for d in c.wfs():
        if jobs(d):
            j = {'runs-on': 'ubuntu-latest', 'timeout-minutes': Raw('3'), 'steps': [{'run': ':'}]}
            d['jobs'] = {P + 'njA': copy.deepcopy(j), **d['jobs'], P + 'njB': {**copy.deepcopy(j), 'needs': [P + 'njA']}, P + 'njC': {**copy.deepcopy(j), 'if': Raw('false')}}


def T_empty(c):
    """empty env: and with: maps, an unused env, an unused id"""
    for d in c.alld():
        for _, j in jobs(d):
            j.setdefault('env', {}) if 'steps' in j else j.setdefault('with', {})
        if jobs(d):
            d.setdefault('env', {})
            d.setdefault('permissions', None) if False else None
        for n, l in enumerate(steps(d)):
            for i, s in enumerate(flat(l)):
                if {'wait', 'wait-all', 'cancel', 'parallel'} & set(s):
                    continue
                s.setdefault('env', {})
                if 'uses' in s:
                    s.setdefault('with', {})


def ownname(s):
    if 'name' not in s:
        s['name'] = 'Run ' + s['run'].strip('\r\n').split('\n')[0] if 'run' in s else None
    return s


OUTS = re.compile(r"steps\.[\w-]+\.outputs\.([\w-]+)|steps\['[\w-]+'\]\.outputs\.([\w-]+)")


def runsteps(c, f):
    """replace each named run step of a job after its checkout by f(step, shell, wd)"""
    names = sorted({a or b for d in c.alld() for a, b in OUTS.findall(json.dumps(d))})
    for d in c.wfs():
        dd = ((d.get('defaults') or {}).get('run') or {})
        for _, j in jobs(d):
            if j.get('container') or not isinstance(j.get('steps'), list):
                continue
            jd = ((j.get('defaults') or {}).get('run') or {})
            if not isinstance(jd, dict):
                continue
            seen = False
            for i, s in enumerate(j['steps']):
                if 'actions/checkout' in s.get('uses', ''):
                    seen = True
                if not seen or 'run' not in s or s.get('background') or 'name' not in s or len(s['run']) > 20000:
                    continue
                sh = s.get('shell', jd.get('shell', dd.get('shell')))
                wd = s.get('working-directory', jd.get('working-directory', dd.get('working-directory')))
                j['steps'][i] = f(s, sh, wd)
    return names


def T_comp(c, depth=1):
    def f(s, sh, wd):
        n = {k: v for k, v in s.items() if k not in ('run', 'shell', 'working-directory')}
        n['uses'] = './.github/actions/zqcomp%d' % depth
        n['with'] = {'zqs': s['run'], 'zqsh': sh or 'bash -e {0}', 'zqwd': wd or '.'}
        return n
    names = runsteps(c, f)
    for i in range(1, depth + 1):
        c.files['.github/actions/zqcomp%d/action.yml' % i] = json.dumps({
            'name': 'zqcomp', 'description': 'x', 'inputs': {k: {'description': 'x', 'required': True} for k in ('zqs', 'zqsh', 'zqwd')},
            'outputs': {n: {'description': 'x', 'value': '${{ steps.i.outputs.%s }}' % n} for n in names},
            'runs': {'using': 'composite', 'steps': [{'id': 'i', 'shell': '${{ inputs.zqsh }}', 'working-directory': '${{ inputs.zqwd }}', 'run': '${{ inputs.zqs }}'} if i == 1 else
                                                     {'id': 'i', 'uses': './.github/actions/zqcomp%d' % (i - 1), 'with': {k: '${{ inputs.%s }}' % k for k in ('zqs', 'zqsh', 'zqwd')}}]}}, indent=1)


def T_ucomp(c):
    """a step with a GitHub action (cache, artifact, setup) into a composite action of its own"""
    names = sorted({a or b for d in c.alld() for a, b in OUTS.findall(json.dumps(d))})
    n = 0
    for d in c.wfs():
        for _, j in jobs(d):
            seen = False
            for i, s in enumerate(j.get('steps') or []):
                b = s.get('uses', '')
                if b.startswith('actions/checkout') and not s.get('with'):
                    seen = True
                elif seen and b.startswith('actions/') and isinstance(s.get('with', {}), dict) and 'background' not in s:
                    w = s.get('with') or {}
                    n += 1
                    c.files[f'.github/actions/zqu{n}/action.yml'] = json.dumps({'name': 'u', 'description': 'x', 'inputs': {f'zqi{q}': {'description': 'x'} for q in range(len(w))}, 'outputs': {o: {'description': 'x', 'value': '${{ steps.i.outputs.%s }}' % o} for o in names},
                                                                                 'runs': {'using': 'composite', 'steps': [{'id': 'i', 'uses': b, 'with': {k: '${{ inputs.zqi%d }}' % q for q, k in enumerate(w)}}]}}, indent=1)
                    x = {k: v for k, v in s.items() if k not in ('uses', 'with')}
                    x['uses'] = f'./.github/actions/zqu{n}'
                    x['with'] = {f'zqi{q}': v for q, v in enumerate(w.values())}
                    x.setdefault('name', 'Run ' + b)
                    j['steps'][i] = x


def T_comp3(c):
    T_comp(c, 3)


def T_js(c):
    def f(s, sh, wd):
        if sh not in (None, 'bash', 'sh'):
            return s
        n = {k: v for k, v in s.items() if k not in ('run', 'shell', 'working-directory')}
        n['uses'] = './.github/actions/zqjs'
        n['with'] = {'zqs': s['run'], 'zqsh': sh or '', 'zqwd': wd or '.'}
        return n
    runsteps(c, f)
    c.files['.github/actions/zqjs/action.yml'] = 'name: zqjs\ndescription: x\ninputs: {zqs: {description: x}, zqsh: {description: x}, zqwd: {description: x}}\nruns: {using: node24, main: m.js}\n'
    c.files['.github/actions/zqjs/m.js'] = """const {spawnSync} = require('child_process'), fs = require('fs'), path = require('path');
const e = process.env, f = path.join(e.RUNNER_TEMP, 'zq' + process.pid + '.sh');
fs.writeFileSync(f, e.INPUT_ZQS);
const a = {'': ['bash', ['-e', f]], bash: ['bash', ['--noprofile', '--norc', '-eo', 'pipefail', f]], sh: ['sh', ['-e', f]]}[e.INPUT_ZQSH];
const env = {...e}; for (const k of ['INPUT_ZQS', 'INPUT_ZQSH', 'INPUT_ZQWD']) delete env[k];
const r = spawnSync(a[0], a[1], {stdio: ['ignore', 'inherit', 'inherit'], cwd: path.resolve(e.INPUT_ZQWD), env});
process.exitCode = r.status === null ? 1 : r.status;
"""


def T_call(c):
    """each workflow with `on: push` alone becomes a called workflow"""
    for p in list(c.wf):
        d = c.docs.get(p)
        if not d or d.get('on') not in ('push', ['push'], {'push': Raw('')}, {'push': None}) or 'concurrency' in d or 'permissions' in json.dumps(d):
            continue
        b = os.path.basename(p)
        n = {k: v for k, v in d.items() if k != 'run-name'}
        n['on'] = {'workflow_call': {}}
        c.docs[p] = {'name': d.get('name', '.github/workflows/' + b), 'on': 'push', 'jobs': {'zqcaller': {'uses': './.github/workflows/zqcalled-' + b, 'secrets': 'inherit'}}}
        c.docs[os.path.dirname(p) + '/zqcalled-' + b] = n


def T_mx1(c):
    """a job without a matrix becomes a matrix of one leg"""
    for d in c.wfs():
        for k, j in jobs(d):
            if 'strategy' not in j and 'uses' not in j and not re.search(r'\b(matrix|strategy)\b', json.dumps(j)):
                j['strategy'] = {'matrix': {P + 'm': [Raw('1')]}}
                j.setdefault('name', k)
                if '${{' not in j['name']:
                    j['name'] += '${{ matrix.zqno }}'


def T_file(c):
    """scripts without an expression go to a file that `source` reads"""
    n = 0
    for d in c.wfs():
        for l in steps(d):
            co = [i for i, s in enumerate(l) if 'actions/checkout' in s.get('uses', '') and 'if' not in s and not s.get('with')]
            for s in flat(l[co[0]:] if co else []):
                if 'run' in s and 'name' in s and '${{' not in s['run'] and s.get('shell', 'bash') == 'bash' and not re.search(r'\$0|BASH_SOURCE|exec ', s['run']):
                    n += 1
                    c.files[f'zqs/{n}.sh'] = s['run']
                    s['run'] = f'. "$GITHUB_WORKSPACE/zqs/{n}.sh"'


def T_slash(c):
    for d in c.alld():
        for l in steps(d):
            for s in flat(l):
                if s.get('uses', '').startswith('./'):
                    s['uses'] += '/'


def T_dupjob(c):
    """each job a second time under another id; the copies are compared with the originals too"""
    for d in c.wfs():
        for k, j in list(jobs(d)):
            t = json.dumps(j)
            if 'steps' in j and not re.search(r'upload-artifact|concurrency|cache|environment|GITHUB_RUN_ID', t):
                n = copy.deepcopy(j)
                n.setdefault('name', k + (' (' + ', '.join('${{ matrix.%s }}' % x for x in j['strategy']['matrix']) + ')' if False else ''))
                d['jobs'][P + 'dup-' + k] = n


def T_outexpr(c):
    """outputs of jobs through an extra level: format of the same value and case()"""
    for d in c.wfs():
        for _, j in jobs(d):
            for k, v in (j.get('outputs') or {}).items() if isinstance(j.get('outputs'), dict) else []:
                p = parts(v)
                if p and len(p) == 1 and p[0][0] == 'x':
                    j['outputs'][k] = '${{ case(' + p[0][1] + " == '', '', " + p[0][1] + ') }}'


def T_unusedin(c):
    """an unused input at every called workflow and composite action, an unused job output"""
    for d in c.alld():
        if isinstance(d.get('on'), dict) and 'workflow_call' in d['on'] and isinstance(d['on']['workflow_call'], dict):
            i = d['on']['workflow_call'].setdefault('inputs', {})
            if isinstance(i, dict):
                i[P + 'in'] = {'type': 'string', 'default': 'x'}
        if 'runs' in d and isinstance(d.get('inputs', {}), dict):
            d.setdefault('inputs', {})[P + 'in'] = {'description': 'x', 'default': 'y'}


def T_exlit(c, runtime=False):
    """literal operands inside expressions -> fromJSON() or format() of the text"""
    def f(e):
        t, out, d = toks(e), [], 0
        for i, x in enumerate(t):
            pv = ''.join(t[:i]).rstrip()[-1:]
            nx = ''.join(t[i + 1:]).lstrip()[:1]
            if re.search(r'hashFiles', e, re.I) or pv == '[' and nx == ']':
                out.append(x)
            elif x[:1] == "'" and len(x) > 1 and not (pv == '(' and re.search(r'(?i)(format|fromjson)\s*\($', ''.join(t[:i]))):
                v = x[1:-1].replace("''", "'")
                out.append('fromJSON(' + lit(json.dumps(v, ensure_ascii=False)) + ')' if i % 2 else "format('{0}', " + x + ')')
            elif re.fullmatch(r'0|[1-9]\d{0,8}', x) and pv not in ('.', '-', '+') and nx != '.':
                out.append(f"fromJSON('{x}')")
            elif x in ('true', 'false', 'null') and pv != '.':
                out.append(f"fromJSON('{x}')")
            else:
                out.append(x)
        return ''.join(out)
    for d in c.alld():
        every(d, f)


def T_exenv(c):
    """literal strings inside expressions of steps -> env context of the workflow"""
    for d in c.wfs():
        if not isinstance(d.get('env', {}), dict) or 'env |' in json.dumps(d) or 'toJSON(env)' in json.dumps(d):
            continue
        n = [0]
        new = {}

        def f(e):
            t = toks(e)
            for i, x in enumerate(t):
                pv = ''.join(t[:i]).rstrip()[-1:]
                if x[:1] == "'" and len(x) > 2 and not re.search(r'hashFiles', e, re.I) and pv != '[':
                    k = f'ZQE{n[0]}'
                    n[0] += 1
                    new[k] = x[1:-1].replace("''", "'")
                    t[i] = 'env.' + k
            return ''.join(t)
        for l in steps(d):
            x = {'jobs': {'x': {'steps': l}}}
            every(x, f)
            l[:] = x['jobs']['x']['steps']
        if new:
            d.setdefault('env', {}).update(new)


def T_chain(c):
    """a chain of many"""
    for t in ('envdown', 'defdown', 'ifnn', 'lit', 'rjob', 'rstep', 'needs', 'runson', 'comp', 'noopstep', 'bracket', 'keyorder'):
        globals()['T_' + t](c)
    c.st = St(flow='leaf', q='"', anchors=True)


def T_chain2(c):
    for t in ('iftrue', 'ifcase', 'litcase', 'joborder', 'mx1', 'js', 'case', 'empty', 'noopjob'):
        globals()['T_' + t](c)
    c.st = St(flow='all')


def T_chain3(c):
    for t in ('ifsuccess', 'ifrt', 'litjoin', 'comp3', 'rmatrix', 'call', 'space'):
        globals()['T_' + t](c)
    c.st = St(comments=True)


def litval(v, m=None, k=None, kd=None):
    """text of a literal that can move to an output, or None"""
    if isinstance(v, Raw):
        return str(v) if re.fullmatch(r'true|false|0|[1-9]\d{0,8}', v) else None
    if not isinstance(v, str) or not v or '${{' in v or len(v) > 4000 or '\r' in v:
        return None
    return v


def back(v, e):
    """expression that gives the literal back with its type"""
    return '${{ ' + (f'fromJSON({e})' if isinstance(v, Raw) else e) + ' }}'


def heredoc(vals):
    return ''.join('{ echo "l%d<<ZQ_EOF"; cat <<\'ZQ_IN\'\n%s\nZQ_IN\necho ZQ_EOF; } >> "$GITHUB_OUTPUT"\n' % (i, v) for i, v in enumerate(vals))


def T_needslit(c):
    """literals of a job come from an output of a new first job"""
    for d in c.wfs():
        vals = []
        for jk, j in jobs(d):
            t = json.dumps(j)
            if re.search(r'needs\.\*|toJSON\(needs\)|steps\.zq', t) or 'toJSON(needs)' in t:
                continue
            one = {'jobs': {'x': j}}
            n0 = len(vals)
            for m, k, kd in fields(one):
                v = litval(m[k])
                if v is None or kd in ('run',) or m is j and kd == 'name' and 'strategy' in j and False:
                    continue
                m[k] = back(m[k], f'needs.zqgen.outputs.l{len(vals)}')
                vals.append(v)
            mx = (j.get('strategy') or {}).get('matrix') if isinstance(j.get('strategy'), dict) else None
            if isinstance(mx, dict) and '${{' not in json.dumps(mx):
                j['strategy']['matrix'] = '${{ fromJSON(needs.zqgen.outputs.l%d) }}' % len(vals)
                vals.append(tojson(mx))
                if 'name' not in j and 'uses' not in j:
                    pass
            if len(vals) > n0:
                n = j.get('needs') or []
                j['needs'] = (n if isinstance(n, list) else [n]) + ['zqgen']
        if vals:
            d['jobs']['zqgen'] = {'runs-on': 'ubuntu-latest', 'timeout-minutes': Raw('3'), 'outputs': {f'l{i}': '${{ steps.g.outputs.l%d }}' % i for i in range(len(vals))}, 'steps': [{'id': 'g', 'shell': 'bash', 'working-directory': '/', 'run': heredoc(vals)}]}


def tojson(v):
    """JSON text of YAML values; numbers as in the source when JSON can hold them"""
    if isinstance(v, dict):
        return '{' + ', '.join(json.dumps(k) + ': ' + tojson(w) for k, w in v.items()) + '}'
    if isinstance(v, list):
        return '[' + ', '.join(tojson(w) for w in v) + ']'
    if isinstance(v, Raw):
        t = tag(v).split(':')[-1]
        if t == 'null':
            return 'null'
        if t == 'bool':
            return v.lower()
        return v if re.fullmatch(r'-?(0|[1-9]\d*)(\.\d+)?([eE][-+]?\d+)?', v) else repr(float(int(v, 0))) if re.fullmatch(r'0[xo][0-9a-fA-F]+', v) else repr(float(v))
    return json.dumps(v, ensure_ascii=False)


def mxform(f):
    def t(c):
        for d in c.wfs():
            for _, j in jobs(d):
                mx = (j.get('strategy') or {}).get('matrix') if isinstance(j.get('strategy'), dict) else None
                if isinstance(mx, dict):
                    f(j, mx)
    return t


def _mxall(j, mx):
    if '${{' not in json.dumps(mx):
        j['strategy']['matrix'] = '${{ fromJSON(' + lit(tojson(mx)) + ') }}'


def _mxvec(j, mx):
    for k in mx:
        if isinstance(mx[k], list) and '${{' not in json.dumps(mx[k]):
            mx[k] = '${{ fromJSON(' + lit(tojson(mx[k])) + ') }}'


def _mxval(j, mx):
    for k in mx:
        if isinstance(mx[k], list):
            for i, v in enumerate(mx[k]):
                if isinstance(v, dict):
                    for a in v:
                        if '${{' not in json.dumps(v[a]):
                            v[a] = '${{ fromJSON(' + lit(tojson(v[a])) + ') }}'
                elif '${{' not in json.dumps(v):
                    mx[k][i] = '${{ fromJSON(' + lit(tojson(v)) + ') }}'


def _strat(j, mx):
    if '${{' not in json.dumps(j['strategy']):
        j['strategy'] = '${{ fromJSON(' + lit(tojson(j['strategy'])) + ') }}'


T_mxall, T_mxvec, T_mxval, T_strat = mxform(_mxall), mxform(_mxvec), mxform(_mxval), mxform(_strat)


def T_steplit(c):
    """literals of a step come from an output of a new first step"""
    for d in c.alld():
        act = 'runs' in d
        for l in steps(d):
            vals = []
            for m, k, kd in fields({'jobs': {'x': {'steps': l}}} if not act else {'runs': {'steps': l}}):
                v = litval(m[k])
                if v is None or kd in ('run', 'name') or m.get('uses', '').startswith('actions/checkout') and False:
                    continue
                m[k] = back(m[k], f'steps.zqlit.outputs.l{len(vals)}')
                vals.append(v)
            if vals and not re.search(r'steps\.\*|toJSON\(steps\)', json.dumps(l)):
                l.insert(0, {'name': P + 'noop', 'id': 'zqlit', 'shell': 'bash', 'working-directory': '/', 'run': heredoc(vals)})
            elif vals:
                l.insert(0, {'name': P + 'noop', 'id': 'zqlit', 'shell': 'bash', 'working-directory': '/', 'run': heredoc(vals)})


def T_envlit(c):
    """literals of a step come from the env context (job env)"""
    for d in c.wfs():
        for _, j in jobs(d):
            if 'steps' not in j or not isinstance(j.get('env', {}), dict) or 'toJSON(env)' in json.dumps(j) or any('env |' in s.get('run', '') for s in flat(j['steps'])):
                continue
            n = 0
            for m, k, kd in list(fields({'jobs': {'x': {'steps': j['steps']}}})):
                v = litval(m[k])
                if v is None or kd in ('run',):
                    continue
                m[k] = back(m[k], f'env.ZQL{n}')
                j.setdefault('env', {})[f'ZQL{n}'] = v
                n += 1


def T_inlit(c):
    """literals of a called workflow come from the default of a new input"""
    for d in c.wfs():
        w = d.get('on').get('workflow_call') if isinstance(d.get('on'), dict) and 'workflow_call' in d['on'] else 0
        if w == 0 or 'toJSON(inputs)' in json.dumps(d):
            continue
        if not isinstance(w, dict):
            w = d['on']['workflow_call'] = {}
        i, n = w.setdefault('inputs', {}), 0
        if not isinstance(i, dict):
            continue
        for m, k, kd in list(fields(d)):
            v = m[k]
            if litval(v) is None or kd in ('run', 'timeout-minutes'):      # known nx8
                continue
            i[f'zql{n}'] = {'type': 'string' if not isinstance(v, Raw) else 'boolean' if v in ('true', 'false') else 'number', 'default': v}
            m[k] = '${{ inputs.zql%d }}' % n
            n += 1


DEFS = {'actions/checkout': {'fetch-depth': Raw('1'), 'repository': '${{ github.repository }}', 'clean': Raw('true'), 'lfs': Raw('false'), 'submodules': Raw('false'), 'persist-credentials': Raw('true'), 'fetch-tags': Raw('false'), 'show-progress': Raw('true'), 'set-safe-directory': Raw('true')},
        'actions/upload-artifact': {'if-no-files-found': 'warn', 'compression-level': '6', 'overwrite': 'false', 'include-hidden-files': 'false', 'name': 'artifact'},
        'actions/download-artifact': {'merge-multiple': 'false', 'repository': '${{ github.repository }}', 'run-id': '${{ github.run_id }}'},
        'actions/cache': {'fail-on-cache-miss': 'false', 'lookup-only': 'false', 'enableCrossOsArchive': 'false', 'save-always': 'false'} and {'fail-on-cache-miss': 'false', 'lookup-only': 'false', 'enableCrossOsArchive': 'false'},
        'actions/cache/restore': {'fail-on-cache-miss': 'false', 'lookup-only': 'false', 'enableCrossOsArchive': 'false'},
        'actions/cache/save': {'enableCrossOsArchive': 'false'},
        'actions/setup-node': {'check-latest': Raw('false'), 'token': "${{ github.server_url == 'https://github.com' && github.token || '' }}", 'always-auth': 'false'} and {'check-latest': Raw('false')},
        'actions/setup-python': {'check-latest': Raw('false'), 'update-environment': Raw('true'), 'allow-prereleases': Raw('false'), 'freethreaded': Raw('false')},
        'actions/setup-go': {'check-latest': Raw('false'), 'cache': Raw('true')}}


def T_defaults(c):
    """defaults written out"""
    for d in c.alld():
        for _, j in jobs(d):
            if isinstance(j.get('strategy'), dict):
                j['strategy'].setdefault('fail-fast', Raw('true'))
            if 'steps' in j:
                j.setdefault('continue-on-error', Raw('false'))
                j.setdefault('timeout-minutes', Raw('360'))
        for l in steps(d):
            for s in flat(l):
                if {'wait', 'wait-all', 'cancel', 'parallel'} & set(s):
                    continue
                s.setdefault('continue-on-error', Raw('false'))
                if 'run' in s and 'runs' not in d:
                    s.setdefault('working-directory', '.') if False else None
                b = s.get('uses', '').split('@')[0]
                if b in DEFS and isinstance(s.get('with', {}), dict):
                    s['with'] = {**DEFS[b], **s.get('with', {})}


def T_onpush(c):
    f = [['push'], {'push': Raw('')}, {'push': {'branches': ['**']}}, {'push': {'branches-ignore': ['zqnope']}}, {'push': {'paths': ['**']}}, {'push': {'tags-ignore': ['v*'], 'branches': ['*/*', '!zq/**']}}, {'push': {'paths-ignore': ['zqnope/**']}},
         {'workflow_dispatch': Raw(''), 'push': {'branches': ['fx/**']}, 'pull_request': Raw('')}, ['push', 'workflow_dispatch']]
    for i, d in enumerate(c.wfs()):
        if d.get('on') == 'push':
            d['on'] = f[i % len(f)]


def T_bg(c):
    """a step in the background and a wait right after it"""
    n = 0
    for d in c.wfs():
        for _, j in jobs(d):
            if any({'wait', 'wait-all', 'cancel', 'parallel'} & set(s) or s.get('background') for s in j.get('steps') or []) or re.search(r'toJSON\(steps\)|steps\.\*', json.dumps(j)):
                continue
            out = []
            for s in j.get('steps') or []:
                out.append(s)
                if 'run' in s or s.get('uses', '').startswith('./'):
                    s.setdefault('id', f'zqb{n}')
                    n += 1
                    s['background'] = Raw('true')
                    out.append({'wait': s['id'], 'if': 'always()', 'name': 'zqnoop'} if False else {'wait': s['id'], 'name': 'zqnoop'})
            if 'steps' in j:
                j['steps'] = out


def T_par(c):
    """a step alone in a parallel group"""
    for d in c.wfs():
        for _, j in jobs(d):
            if any({'wait', 'wait-all', 'cancel', 'parallel'} & set(s) or s.get('background') for s in j.get('steps') or []) or re.search(r'toJSON\(steps\)|steps\.\*', json.dumps(j)):
                continue
            if 'steps' in j:
                for i, s in enumerate(j['steps']):
                    s.setdefault('id', f'zqp{i}')      # known pb1: a crash without ids
                j['steps'] = [{'parallel': [s]} if 'run' in s or s.get('uses', '').startswith('./') else s for s in j['steps']]


SHX = {'bash': 'bash --noprofile --norc -eo pipefail {0}', 'sh': 'sh -e {0}', 'python': 'python {0}'}


def T_shellx(c):
    """builtin shells as custom commands"""
    for d in c.wfs():
        for _, j in jobs(d):
            dd = {**((d.get('defaults') or {}).get('run') or {}), **(((j.get('defaults') or {}).get('run') or {}) if isinstance((j.get('defaults') or {}).get('run') or {}, dict) else {'shell': '?'})}
            for s in flat(j.get('steps') or []):
                if 'run' in s and s.get('shell', dd.get('shell')) in SHX:
                    s['shell'] = SHX[s.get('shell', dd.get('shell'))]
                elif 'run' in s and 'shell' not in s and 'shell' not in dd and not j.get('container'):
                    s['shell'] = 'bash -e {0}'


def T_envfile(c):
    """the env of a job is written to GITHUB_ENV by a first step"""
    for d in c.wfs():
        for _, j in jobs(d):
            e = j.get('env')
            if not isinstance(e, dict) or not e or 'steps' not in j or j.get('container') or 'env.' in json.dumps(j.get('outputs', '')) or 'steps.' in json.dumps(e) or set(e) & set(d.get('env') or {}) or any(isinstance(v, Raw) for v in e.values()):
                continue
            del j['env']
            j['steps'].insert(0, {'name': P + 'noop', 'shell': 'bash', 'working-directory': '/', 'env': {f'ZQ_{k}': v for k, v in e.items()},
                                  'run': ''.join('{ echo "%s<<ZQ_EOF"; printf \'%%s\\n\' "$ZQ_%s"; echo ZQ_EOF; } >> "$GITHUB_ENV"\n' % (k, k) for k in e)})


def outs(f):
    rx = re.compile(r'echo "([\w-]+)=([^"]*)" >> "\$GITHUB_(OUTPUT|ENV)"')

    def t(c):
        for d in c.alld():
            for l in steps(d):
                for s in flat(l):
                    if 'run' in s and s.get('shell', 'bash') in ('bash', 'sh', 'bash -e {0}'):
                        s['run'] = rx.sub(f, s['run'])
    return t


T_outhd = outs(lambda m: '{ echo "%s<<ZQ E"; echo "%s"; echo "ZQ E"; } >> "$GITHUB_%s"' % (m[1], m[2], m[3]))
T_outpf = outs(lambda m: 'printf \'%%s=%%s\' %s "%s" >> "$GITHUB_%s"; echo >> "$GITHUB_%s"' % (m[1], m[2], m[3], m[3]))
T_outcrlf = outs(lambda m: 'printf \'%%s=%%s\\r\\n\' %s "%s" >> "$GITHUB_%s"' % (m[1], m[2], m[3]))
T_setout = outs(lambda m: '{ echo; echo "::set-output name=%s::%s"; }' % (m[1], m[2]) if m[3] == 'OUTPUT' else m[0])


def T_conc(c):
    for d in c.wfs():
        for o in [d] + [j for _, j in jobs(d)]:
            x = o.get('concurrency')
            if isinstance(x, str):
                o['concurrency'] = {'group': x, 'cancel-in-progress': Raw('false')}
            elif isinstance(x, dict) and set(x) == {'group'}:
                o['concurrency'] = x['group']


def scal(v):
    return isinstance(v, str)


def T_ctrform(c):
    """container and service images: string, mapping, expression"""
    n = 0
    f = [lambda v: {'image': v}, lambda v: '${{ ' + lit(v) + ' }}', lambda v: {'image': "${{ format('{0}', " + lit(v) + ') }}', 'env': {}}, lambda v: '${{ fromJSON(' + lit(json.dumps({'image': v})) + ') }}']
    for d in c.wfs():
        for _, j in jobs(d):
            x = j.get('container')
            if isinstance(x, str) and x and '${{' not in x:
                j['container'] = f[n % 4](x)
                n += 1
            elif isinstance(x, dict) and 'credentials' not in x and '${{' not in json.dumps(x):
                j['container'] = '${{ fromJSON(' + lit(tojson(x)) + ') }}'
            for k, v in (j.get('services') or {}).items() if isinstance(j.get('services'), dict) else []:
                if isinstance(v, dict) and '${{' not in json.dumps(v):
                    j['services'][k] = '${{ fromJSON(' + lit(tojson(v)) + ') }}'


def T_ctrenv(c):
    """env of a container job: the job env moves to container.env"""
    for d in c.wfs():
        for _, j in jobs(d):
            if j.get('container') and isinstance(j.get('env'), dict) and 'env.' not in json.dumps(j) and 'steps' not in json.dumps(j['env']):
                x = j['container']
                if isinstance(x, str):
                    x = {'image': x}
                if set(x.get('env') or {}) & set(j['env']) or set(d.get('env') or {}) & set(j['env']):
                    continue
                x['env'] = {**(x.get('env') or {}), **j.pop('env')}
                j['container'] = x


def T_mxinc(c):
    """vectors of scalars -> the same legs as an include list"""
    import itertools
    for d in c.wfs():
        for _, j in jobs(d):
            m = (j.get('strategy') or {}).get('matrix') if isinstance(j.get('strategy'), dict) else None
            if isinstance(m, dict) and m and 'include' not in m and 'exclude' not in m and all(isinstance(v, list) and all(scal(x) and '${{' not in x for x in v) for v in m.values()):
                j['strategy']['matrix'] = {'include': [dict(zip(m, t)) for t in itertools.product(*m.values())]}


def T_mxexc(c):
    """one more value that exclude removes again"""
    for d in c.wfs():
        for _, j in jobs(d):
            m = (j.get('strategy') or {}).get('matrix') if isinstance(j.get('strategy'), dict) else None
            if isinstance(m, dict) and '${{' not in json.dumps(m):
                ks = [k for k in m if k not in ('include', 'exclude') and isinstance(m[k], list)]
                if ks:
                    m[ks[0]] = ['zqgone'] + m[ks[0]]
                    m['exclude'] = (m.get('exclude') or []) + [{ks[0]: 'zqgone'}]


def T_chain4(c):
    for t in ('onpush', 'needslit', 'steplit', 'ifiso', 'defaults', 'rjob', 'inlit') if False else ('onpush', 'defaults', 'steplit', 'needslit', 'inlit', 'keyorder'):
        globals()['T_' + t](c)


# ---------- modes ----------
def M_none(w):
    pass


def ren_dir(suffix):
    def f(w):
        n = os.path.dirname(w) + suffix
        os.makedirs(os.path.dirname(n), exist_ok=True)
        shutil.move(w, n)
        return n
    return f


def symlink_dir(w):
    n = w + '-real'
    shutil.move(w, n)
    os.symlink(n, w)
    return w


MODES = {'par1': (['--parallel', '1'], None), 'par8': (['--parallel', '8'], None), 'iso': (['--isolate', '--parallel', '3'], None), 'blank': ([], ren_dir("/a b 'q' ü/$x")), 'link': ([], symlink_dir),
         'cache': (['CACHE'], None), 'one': (['ONE'], None), 'jobs': (['JOBS'], None)}


GC = ['core.quotepath=false', 'diff.noprefix=true', 'diff.mnemonicPrefix=true', 'status.showUntrackedFiles=no', 'status.showUntrackedFiles=all', 'color.ui=always', 'column.ui=always', 'status.short=true', 'status.branch=true', 'status.relativePaths=false', 'log.showSignature=true',
      'core.abbrev=4', 'core.abbrev=no', 'diff.external=/bin/false', 'diff.renames=copies', 'diff.ignoreSubmodules=all', 'submodule.recurse=true', 'core.hooksPath=/nonexistent', 'core.fileMode=false', 'core.symlinks=false', 'core.ignoreCase=true', 'core.eol=crlf', 'core.autocrlf=true', 'core.autocrlf=input',
      'core.safecrlf=true', 'index.version=4', 'core.splitIndex=true', 'core.untrackedCache=true', 'core.fsmonitor=true', 'feature.manyFiles=true', 'core.preloadIndex=false', 'core.checkStat=minimal', 'core.trustctime=false', 'core.logAllRefUpdates=always', 'core.commentChar=;', 'gc.auto=1', 'protocol.version=0',
      'protocol.file.allow=never', 'fetch.prune=true', 'fetch.fsckObjects=true', 'transfer.fsckObjects=true', 'transfer.hideRefs=refs/heads', 'uploadpack.allowAnySHA1InWant=false', 'uploadpack.hideRefs=refs', 'init.defaultBranch=trunk', 'init.defaultObjectFormat=sha256', 'init.defaultRefFormat=reftable', 'init.templateDir=/nonexistent', 'checkout.defaultRemote=x', 'checkout.guess=false',
      'advice.detachedHead=false', 'clean.requireForce=false', 'core.sharedRepository=group', 'core.bigFileThreshold=1', 'core.pager=false', 'pager.log=true', 'format.pretty=oneline', 'log.date=relative', 'log.decorate=full', 'log.follow=true', 'log.mailmap=true', 'credential.helper=', 'user.useConfigOnly=true',
      'commit.gpgSign=true', 'tag.gpgSign=true', 'merge.ff=no', 'pull.rebase=true', 'rerere.enabled=true', 'branch.autoSetupMerge=always', 'push.default=nothing', 'i18n.logOutputEncoding=UTF-8', 'core.attributesFile=/nonexistent', 'core.excludesFile=/nonexistent', 'diff.orderFile=/nonexistent', 'diff.suppressBlankEmpty=true', 'diff.wordRegex=.', 'diff.algorithm=histogram', 'diff.statGraphWidth=1',
      'diff.relative=true', 'status.renames=false', 'log.excludeDecoration=refs/*', 'log.showRoot=false', 'core.quotePath=true', 'interactive.diffFilter=false', 'core.maxTreeDepth=2', 'core.warnAmbiguousRefs=false', 'pack.writeReverseIndex=false', 'maintenance.auto=false', 'grep.lineNumber=true', 'trace2.normalTarget=2', 'worktree.guessRemote=true']


def EV(k):
    """host settings that a GitHub run cannot see: name -> (extra env, unset, git config, shell prefix)"""
    if k.startswith('gc:'):
        return {}, [], k[3:], ''
    return {'umask077': ({}, [], None, 'umask 077; '), 'umask000': ({}, [], None, 'umask 000; '), 'nofile': ({}, [], None, 'ulimit -n 128; '), 'stdinclosed': ({}, [], None, 'exec 0<&-; '), 'stdindata': ({}, [], None, 'yes | '), 'lcC': ({'LC_ALL': 'C'}, [], None, ''), 'lcPOSIX': ({'LANG': 'POSIX'}, ['LC_ALL'], None, ''),
            'lcturk': ({'LC_ALL': 'tr_TR.UTF-8'}, [], None, ''), 'tz': ({'TZ': 'Asia/Kolkata'}, [], None, ''), 'tzbad': ({'TZ': ':nope'}, [], None, ''), 'home blank': ({'HOME': S + '/home b/x y'}, [], None, ''), 'nohome': ({}, ['HOME'], None, ''), 'tmp blank': ({'TMPDIR': S + "/tmp b/x 'y"}, [], None, ''), 'tmp slash': ({'TMPDIR': S + '/tmp//'}, [], None, ''),
            'tmp rel': ({'TMPDIR': '../tmprel'}, [], None, ''), 'tmp link': ({'TMPDIR': S + '/tmplink'}, [], None, ''), 'path empty': ({'PATH': ':' + os.environ['PATH'] + ':'}, [], None, ''), 'path dot': ({'PATH': '.:' + os.environ['PATH']}, [], None, ''), 'shell': ({'SHELL': '/bin/false'}, [], None, ''), 'cdpath': ({'CDPATH': '/usr:/'}, [], None, ''),
            'posix': ({'POSIXLY_CORRECT': '1'}, [], None, ''), 'term': ({'TERM': 'dumb', 'NO_COLOR': '1', 'CLICOLOR_FORCE': '1'}, [], None, ''), 'gitdir': ({'GIT_DIR': '.git'}, [], None, ''), 'gitdirabs': ({'GIT_DIR': '@W/.git', 'GIT_WORK_TREE': '@W'}, [], None, ''), 'gitindex': ({'GIT_INDEX_FILE': '.git/index'}, [], None, ''), 'gitprefix': ({'GIT_PREFIX': 'sub/'}, [], None, ''),
            'gitpager': ({'GIT_PAGER': 'false', 'PAGER': 'false'}, [], None, ''), 'gitopt': ({'GIT_OPTIONAL_LOCKS': '0', 'GIT_LITERAL_PATHSPECS': '1'}, [], None, ''), 'gitglob': ({'GIT_ICASE_PATHSPECS': '1'}, [], None, ''), 'gitns': ({'GIT_NAMESPACE': 'x'}, [], None, ''), 'gitceil': ({'GIT_CEILING_DIRECTORIES': '/'}, [], None, ''), 'gitnosys': ({'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}, [], None, ''),
            'gitcount': ({'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'core.abbrev', 'GIT_CONFIG_VALUE_0': '5'}, [], None, ''), 'lazy': ({'GIT_NO_LAZY_FETCH': '1'}, [], None, ''), 'runnervars': ({'RUNNER_TEMP': '/nonexistent', 'RUNNER_OS': 'Windows', 'GITHUB_WORKSPACE': '/nonexistent', 'GITHUB_ENV': '/nonexistent', 'CI': 'false', 'GITHUB_ACTIONS': 'x', 'INPUT_TAG': 'host', 'STATE_s': 'host'}, [], None, ''),
            'pathnode': ({'NODE_PATH': '/nonexistent', 'PYTHONPATH': '/nonexistent', 'PYTHONSAFEPATH': '1', 'PYTHONDONTWRITEBYTECODE': '1'}, [], None, ''), 'gomax': ({'GOMAXPROCS': '1', 'GODEBUG': 'asyncpreemptoff=1'}, [], None, ''), 'nice': ({}, [], None, 'nice -n 19 '), 'cwdsub': ({}, [], None, 'cd sub; '), 'cwddot': ({}, [], None, 'cd .github/workflows; '), 'cwddir': ({}, [], None, 'cd /; CWD ')}[k]


def lcienv(w, k, *a):
    x, un, gc, pre = EV(k)
    e = {**env(), **{q: v.replace('@W', w) for q, v in x.items()}}
    for q in un:
        e.pop(q, None)
    for d in ('/home b/x y', "/tmp b/x 'y", '/tmp'):
        os.makedirs(S + d, exist_ok=True)
    os.makedirs(os.path.dirname(w) + '/tmprel', exist_ok=True)
    if not os.path.lexists(S + '/tmplink'):
        os.symlink(S + '/tmp', S + '/tmplink')
    if gc:
        n, _, v = gc.partition('=')
        if n.startswith('url.'):
            n, v = 'url.https://x.invalid/.insteadOf', 'https://github.com/'
        subprocess.run(['git', 'config', n, v], cwd=w, env=env(), check=True)
    ex = f"'{LCI}' run --json --no-cache --parallel 4 " + ' '.join(a) if LCI != 'lci' else 'lci run --json --no-cache --parallel 4 ' + ' '.join(a)
    if pre.endswith('CWD '):
        pre, ex = 'cd /; ', ex + f" --cwd '{w}'"
    with open(S + '/lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        p = subprocess.run(['bash', '-c', pre + ex], cwd=w, env=e, capture_output=True, text=True, errors='replace', timeout=100)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        d = {'error': {'code': 'NOJSON', 'message': p.stdout[-600:] + p.stderr[-600:]}}
    d['exit'] = p.returncode
    return d


def R_worktree(w):
    n = os.path.dirname(w) + '/wt'
    subprocess.run('git checkout -q --detach && git worktree add -q ../wt fx/mn', shell=True, cwd=w, env=env(), check=True)
    return n


def R_cmd(cmd, sub='r'):
    def f(w):
        subprocess.run(cmd, shell=True, cwd=w, env=env(), check=True)
        return os.path.dirname(w) + '/' + sub
    return f


REPOS = {'worktree': R_worktree, 'shallow': R_cmd('git clone -q --depth 1 file://$PWD ../s && git -C ../s remote set-url origin https://github.com/sankalphs/lci-difftest.git && git -C ../s update-ref -d refs/remotes/origin/fx/mn; git -C ../s branch --unset-upstream', 's'),
         'shared': R_cmd('git clone -q --shared . ../s && git -C ../s remote set-url origin https://github.com/sankalphs/lci-difftest.git && git -C ../s update-ref -d refs/remotes/origin/fx/mn; git -C ../s branch --unset-upstream', 's'),
         'reftable': R_cmd('git refs migrate --ref-format=reftable'), 'packed': R_cmd('git gc -q && git pack-refs --all'), 'noremote': R_cmd('git remote remove origin'), 'splitindex': R_cmd('git update-index --split-index'), 'sepgitdir': R_cmd('git init -q --separate-git-dir ../gd .'),
         'submod': R_cmd('git init -q ../sup && git -c protocol.file.allow=always -C ../sup submodule add -q -b fx/mn file://$PWD m 2>/dev/null && git -C ../sup/m remote set-url origin https://github.com/sankalphs/lci-difftest.git && git -C ../sup/m update-ref -d refs/remotes/origin/fx/mn; git -C ../sup/m branch --unset-upstream', 'sup/m'),
         'untracked': R_cmd('mkdir -p zu/.git2 && echo x > zu/f && echo y > "zu/ü n"'), 'touched': R_cmd('find . -path ./.git -prune -o -type f -exec touch -d "2001-01-01" {} +'), 'ignored': R_cmd('echo "*.zz" >> .git/info/exclude; echo a > data/x.zz || true'), 'stash': R_cmd('echo x > zu.txt; git add zu.txt; git -c user.name=d -c user.email=d@example.invalid stash -q'),
         'badhook': R_cmd('printf "#!/bin/sh\nexit 1\n" > .git/hooks/post-checkout; chmod +x .git/hooks/post-checkout; cp .git/hooks/post-checkout .git/hooks/reference-transaction; cp .git/hooks/post-checkout .git/hooks/post-index-change'), 'lock': R_cmd('touch .git/index.lock')}

# ---------- running ----------
def env():
    e = L.clean_env()
    e['HOME'], e['TMPDIR'] = S + '/home', S + '/tmp'
    return e


def commit(w):
    e = env()
    subprocess.run(['git', 'init', '-q', '-b', 'fx/mn', w], env=e, check=True)
    for a in (['config', 'core.autocrlf', 'false'], ['remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'], ['add', '-A']):
        subprocess.run(['git', *a], cwd=w, env=e, check=True)
    subprocess.run(['git', '-c', 'user.name=d', '-c', 'user.email=d@example.invalid', 'commit', '-qm', 'fixture x'], cwd=w, env=dict(e, GIT_COMMITTER_DATE='2026-12-24T00:00:00Z', GIT_AUTHOR_DATE='2026-12-24T00:00:00Z'), check=True)


def lci(w, *a, cmd='run', limit=600):
    t = time.time()
    with open(S + '/lock', 'w') as lk:      # one lci at a time
        fcntl.flock(lk, fcntl.LOCK_EX)
        p = subprocess.run([LCI, cmd, '--json', *a], cwd=w, env=env(), capture_output=True, text=True, errors='replace', timeout=limit)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        d = {'error': {'code': 'NOJSON', 'message': p.stdout[-600:] + p.stderr[-600:]}}
    d['exit'], d['sec'] = p.returncode, time.time() - t
    return d


VOL = [(re.compile(r'[0-9]{8}T[0-9]{6}Z-[0-9a-f]{4}'), 'RID'), (re.compile(r'\b17\d{12,14}(-\d+)?\b'), 'GRID'), (re.compile(r'"artifact-(id|digest|url)": "[^"]*"'), r'"artifact-\1": "X"'), (re.compile(r'\b[0-9a-f]{40}\b'), 'SHA'), (re.compile(r'"check_run_id": \d+'), 'CR'), (re.compile(r'lci-temp-\d+'), 'TMP'),
       (re.compile(r'"conclusion": "cancelled", "outcome": "cancelled"'), '"conclusion": "skipped", "outcome": "skipped"')]      # filed: a `cancel:` right after the start


def clean(v):
    if not isinstance(v, str):
        return v
    if '"zqlit"' in v:
        v = re.sub(r'(?s), "zqlit": \{ "outputs": \{.*?\}, "conclusion": "\w+", "outcome": "\w+" \}|"zqlit": \{ "outputs": \{.*?\}, "conclusion": "\w+", "outcome": "\w+" \},? ?', '', v)
    for a, b in VOL:
        v = a.sub(b, v)
    v = re.sub(r',? ?"zqin": "\w*"', '', v)
    v = re.sub(r',? ?"[\w-]+": ""', '', v).replace('{ ,', '{').replace('{,', '{').replace('{  }', '{}').replace('{ }', '{}')
    return re.sub(r'(?i)zq', '', v)


def table(d):
    """observables of a run: {(job key, leg): row}, run-level facts"""
    r = d.get('result') or {}
    ld = r.get('log_dir')
    if not ld:
        return {}, {'error': json.dumps(d.get('error'))[:700], 'exit': d['exit']}
    f = json.load(open(ld + '/result.json'))
    ann = collections.defaultdict(list)
    for a in f.get('annotations') or []:
        ann[(a.get('job'), a.get('leg', 0))].append((a['level'], clean(a.get('title') or ''), clean(a['message'])))
    out = {}
    for j in f['jobs']:
        key = clean(j['key'].replace('/zqcaller', '')) if '/zqcaller/' in j['key'] else clean(j['key'])
        for i, g in enumerate(j.get('legs') or [{'status': j['status'], 'reason': j.get('reason', ''), 'name': j.get('name')}]):
            st, m = [], []
            for s in g.get('steps') or []:
                if (s.get('name') or '').startswith(('zqnoop', 'Wait for parallel steps')):
                    continue
                st.append((clean(re.sub(r'\$\{\{.*?\}\}', '<e>', re.sub(r'\.(?=/?\.github/actions/)|/$', '', s.get('name') or ''))), *['skipped' if q == 'cancelled' else q for q in (s.get('outcome'), s.get('conclusion') or s.get('status'))]))
                p = os.path.join(ld, s.get('log') or '')
                if s.get('log') and os.path.isfile(p):
                    for ln in open(p, encoding='utf-8', errors='replace').read().split('\n'):
                        if ln.startswith('DIFF::'):
                            k, _, v = ln[6:].rstrip('\r').partition('=')
                            m.append((clean(k), clean(v)))
            idx = g.get('index', i)
            o = ((f.get('leg_outputs') or {}).get(j['key']) or {}).get(str(idx))
            out[(key, idx)] = {'c': g.get('status'), 'why': clean(g.get('reason') or ''), 'err': clean(g.get('error') or ''), 'name': '<e>' if '${{' in (g.get('name') or '') else clean((g.get('name') or '').replace('zqcaller / ', '')), 'steps': st, 'm': m, 'cached': g.get('cached'),
                               'ann': sorted(ann.get((j['key'], idx), [])), 'out': {k: clean(v) for k, v in (o or {}).items() if v}}
    glob_ = {'ok': f.get('ok'), 'exit': d['exit'], 'gaps': sorted(clean(json.dumps({k: v for k, v in g.items() if k in ('kind', 'reason', 'job', 'type', 'uses')})) for g in f.get('gaps') or []), 'err': (d.get('error') or {}).get('code'),
             'invalid': [(os.path.basename(x['file']), clean(x['message'])) for x in f.get('invalid_workflows') or []], 'missing': [x['name'] for x in f.get('missing_secrets') or []]}
    return out, glob_


def compare(A, B, skip=()):
    """list of (class, key, a, b)"""
    a, ga = A
    b, gb = B
    out = [('global.' + k, '', ga.get(k), gb.get(k)) for k in sorted(set(ga) | set(gb)) if ga.get(k) != gb.get(k)]
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k), b.get(k)
        if x is None or y is None:
            z = x or y
            if x is None and re.search(r'/(njA|njB|njC|dup-|caller$|gen$)', k[0]):
                continue
            if x is None and False or (k[0], '*') in skip:
                continue
            out.append(('only ' + ('variant' if x is None else 'base'), k, z['c'] + ' ' + z['why'], z['err']))
            continue
        for f in ('c', 'why', 'err', 'name', 'steps', 'ann', 'out'):
            if x[f] != y[f] and (k[0], f) not in skip:
                p, q = x[f], y[f]
                if isinstance(p, list):
                    p, q = [z for z in p if z not in q], [z for z in q if z not in p]
                elif isinstance(p, dict):
                    ks = [z for z in set(p) | set(q) if p.get(z) != q.get(z)]
                    p, q = {z: p.get(z) for z in ks}, {z: q.get(z) for z in ks}
                out.append((f, k, p, q))
        if x['m'] != y['m']:
            da, db = collections.OrderedDict(), collections.OrderedDict()
            for m, z in ((x['m'], da), (y['m'], db)):
                for i, v in m:
                    z.setdefault(i, []).append(v)
            ks = [z for z in list(da) + [z for z in db if z not in da] if da.get(z) != db.get(z) and (k[0], 'm.' + z) not in skip]
            for z in ks:
                out.append(('m.' + z, k, da.get(z), db.get(z)))
            if not ks and da == db and (k[0], 'order') not in skip:
                out.append(('order', k, [z for z, _ in x['m']], [z for z, _ in y['m']]))
    return out


def dups(A):
    """the copy of a job against the job"""
    a, _ = A
    t = {}
    u = {}
    for (k, i), v in a.items():
        m = re.match(r'(.*/)dup-(.*)$', k)
        if m and (m[1] + m[2], i) in a:
            t[(m[1] + m[2], i)] = a[(m[1] + m[2], i)]
            u[(m[1] + m[2], i)] = v
    return compare((t, {}), (u, {}))


def make(fx, t, mode=None):
    src = fx if os.path.isdir(fx) and '/' in fx else f'{ROOT}/fixtures/{fx}'
    w = f'{S}/t/{os.getpid()}-{os.path.basename(src)}-{t}/r'
    if os.path.lexists(os.path.dirname(w)):
        shutil.rmtree(os.path.dirname(w))
    shutil.copytree(src, w, symlinks=True)
    c = Ctx(w)
    if t in ('BASE', 'BASE2') or mode:
        pass      # source text as it is
    else:
        globals()['T_' + t](c)
        c.save()
    commit(w)
    if mode and mode[1]:
        w = mode[1](w)
    return w


def go(fx, t):
    if t.startswith(('env:', 'ienv:')):
        w = make(fx, 'e', ([], None))
        return table(lcienv(w, t.split(':', 1)[1], *(['--isolate'] if t[0] == 'i' else []))), w
    if t in ('twice', 'iso2', 'iso2seq'):      # the second run of one clone
        w = make(fx, t, ([], None))
        o = ['--no-cache', '--parallel', '4' if t == 'twice' else '3' if t == 'iso2' else '1'] + (['--isolate'] if t != 'twice' else [])
        lci(w, *o)
        return table(lci(w, *o)), w
    if t.startswith('ev:'):
        w = make(fx, 'e', ([], None))
        for p in glob.glob(w + '/.github/workflows/*.y*ml'):
            x = open(p, encoding='utf-8').read()
            open(p, 'w', encoding='utf-8').write(re.sub(r'(?m)^on: push$', 'on: [push, pull_request, workflow_dispatch, delete, create, issues]', x))
        subprocess.run(['git', '-c', 'user.name=d', '-c', 'user.email=d@example.invalid', 'commit', '-qam', 'fixture x'], cwd=w, env=env(), check=True)
        return table(lci(w, '--no-cache', '--parallel', '4', '--event', t[3:])), w
    if t == 'plan':       # what the plan says against the run
        w = make(fx, t, ([], None))
        d = lci(w, cmd='plan')
        R, g = table(lci(w, '--no-cache', '--parallel', '4'))
        P_ = {}
        for f in d['result']['workflows']:
            for j in f.get('jobs') or []:
                for i, l in enumerate(j.get('legs') or [{}]):
                    P_[(j.get('key') or f['file'] + '/' + j['id'], l.get('index', i))] = (j, l)
        out = {k: dict(v) for k, v in R.items()}
        for k in sorted(set(R) | set(P_)):
            v, q = R.get(k), P_.get(k)
            if v is None or q is None:
                print('   plan/run', k, 'only in the', 'plan' if v is None else 'run', (v or {}).get('c'), (v or {}).get('why'), json.dumps(q)[:200] if q else '')
                continue
            nm = clean(q[1].get('name') or q[0].get('name') or '')
            if nm != v['name'] and '${{' not in nm:
                print('   plan/run name', k, nm, '|', v['name'])
            ps = [x.get('name') for x in q[1].get('steps') or q[0].get('steps') or []]
            if v['steps'] and len(ps) != len([x for x in v['steps'] if not x[0].startswith('Post ') and not x[0].endswith('(post)')]):
                print('   plan/run steps', k, len(ps), len(v['steps']))
            st = q[0].get('status')
            if (st == 'skip') != (v['c'] == 'skipped') and not (q[0].get('if') or '') and v['why'] not in ('skip:needs-failed', 'skip:needs-skipped'):
                print('   plan/run status', k, st, q[0].get('reason'), v['c'], v['why'])
        return (out, g), w
    if t == 'views':      # --events, the envelope, result.json and `lci logs` of one run
        w = make(fx, t, ([], None))
        with open(S + '/lock', 'w') as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            p = subprocess.run([LCI, 'run', '--events', '--no-cache', '--parallel', '4'], cwd=w, env=env(), capture_output=True, text=True, errors='replace', timeout=100)
        ls = [json.loads(x) for x in p.stdout.splitlines()]
        E = ls[-1]
        F = json.load(open(E['result']['log_dir'] + '/result.json'))
        ends = {}
        for e in ls[:-1]:
            b = e.get('data') or e
            ty = e.get('type') or e.get('event')
            if 'step' in b and re.search('step.*(end|done|finish)|step_end', str(ty)):
                ends[(b['job'], b['leg'], b['step'])] = b
        print('   event types', collections.Counter(e.get('type') or e.get('event') for e in ls[:-1]))
        for j in F['jobs']:
            for l in j.get('legs') or []:
                for s in l.get('steps') or []:
                    b = ends.pop((j['key'], l['index'], s['number']), None)
                    if b is None:
                        if s['mode'] not in ('skipped',) and s['status'] != 'skipped':
                            print('   no end event', j['key'], l['index'], s['number'], s['status'], s['mode'])
                    elif any(b[q] != s[q] for q in ('status', 'outcome', 'conclusion', 'exit_code', 'reason', 'error') if q in b):
                        print('   event/result', j['key'], s['number'], b, {q: s[q] for q in ('status', 'outcome', 'conclusion', 'exit_code', 'reason', 'error')})
        for k in ends:
            print('   event only', k, ends[k])
        for q in E['result']:
            if q in F and json.dumps(F[q]) != json.dumps(E['result'][q]) and q not in ('jobs', 'failures', 'log_dir'):
                print('   envelope/result.json', q, json.dumps(E['result'][q])[:200], '|', json.dumps(F[q])[:200])
        return table({**E, 'exit': p.returncode}), w
    if t.startswith(('repo:', 'irepo:')):
        w = make(fx, 'e', ([], REPOS[t.split(':', 1)[1]]))
        return table(lci(w, '--no-cache', '--parallel', '4', *(['--isolate'] if t[0] == 'i' else []))), w
    if t not in MODES:
        w = make(fx, t)
        return table(lci(w, '--no-cache', '--parallel', '4')), w
    args, _ = MODES[t]
    w = make(fx, t, MODES[t])
    if args == ['CACHE']:
        lci(w, '--parallel', '4')
        return table(lci(w, '--parallel', '4')), w
    if args == ['ONE']:       # each workflow alone
        rs, gl = {}, {'ok': True}
        for p in sorted(glob.glob(w + '/.github/workflows/*.y*ml')):
            if not re.search(r'on: *workflow_call|on:\s+workflow_call|workflow_call:', open(p, encoding='utf-8').read()):
                r, g = table(lci(w, '--no-cache', '--parallel', '2', '--workflow', os.path.basename(p)))
                rs.update(r)
        return (rs, {}), w
    if args == ['JOBS']:      # each job with the jobs that it needs
        A, _ = table(lci(w, '--no-cache', '--parallel', '4'))
        rs = {}
        ks = sorted({k for k, _ in A})
        for k in ks:
            if k.count('/') == 1:
                r, g = table(lci(w, '--no-cache', '--parallel', '4', '--job', k))
                rs.update({q: v for q, v in r.items() if q[0] == k or q[0].startswith(k + '/')})
        return (rs, {}), w
    return table(lci(w, '--no-cache', *(args if '--parallel' in args else args + ['--parallel', '4']))), w


def short(v, n=170):
    v = json.dumps(v, ensure_ascii=False)
    return v if len(v) <= n else v[:n] + '…'


def main():
    a = sys.argv[1:]
    fx = a[0]
    ts = a[a.index('-t') + 1].split(',') if '-t' in a else ['all']
    ev = re.findall(r"'([\w ]+)': \(\{", open(__file__).read())
    ts = [y for x in ts for y in ({'envs': ['env:' + k for k in ev], 'ienvs': ['ienv:' + k for k in ev], 'gits': ['env:gc:' + k for k in GC], 'igits': ['ienv:gc:' + k for k in GC], 'repos': ['repo:' + k for k in REPOS], 'irepos': ['irepo:' + k for k in REPOS]}.get(x) or [x])]
    if ts == ['all']:
        ts = [k[2:] for k in globals() if k.startswith('T_')] + ['par1', 'par8', 'iso', 'blank', 'link', 'cache']
    name = os.path.basename(fx.rstrip('/'))
    A, w0 = go(fx, 'BASE')
    B, _ = go(fx, 'BASE2')
    skip = {(k[0], f) for f, k, *_ in compare(A, B) if k} | {(k[0], '*') for f, k, *_ in compare(A, B) if k and f.startswith('only')}
    nm = sum(len(v['m']) for v in A[0].values())
    print(f'== {name}: {len(A[0])} legs, {nm} markers, unstable {len(skip)}', A[1].get('error') or '', flush=True)
    for t in ts:
        t0 = time.time()
        try:
            V, w = go(fx, t)
        except Exception as x:
            print('--', t, 'FAILED', repr(x)[:300], flush=True)
            continue
        D = compare(A, V, skip) + (dups(V) if t == 'dupjob' else [])
        json.dump([[c, list(k) if k else '', x, y] for c, k, x, y in D], open(f'{S}/res/{name}-{re.sub(chr(47), "_", t)}.json', 'w'), indent=1, ensure_ascii=False)
        print(f'-- {t}: {len(D)} differences in {len({k for _, k, *_ in D})} legs, {time.time() - t0:.0f} s', flush=True)
        cl = collections.defaultdict(list)
        for d in [d for d in D if not d[0].startswith('global')]:
            cl[re.sub(r'\d+', 'N', d[0])].append(d)
        for d in D:
            if d[0].startswith('global'):
                print('     ', d[0], short(d[2], 500), '->', short(d[3], 500))
        for k, v in sorted(cl.items(), key=lambda q: -len(q[1])) if '-v' in a else list(sorted(cl.items(), key=lambda q: -len(q[1])))[:6]:
            _, kk, x, y = v[0]
            print(f'     {len(v)}x {k} | {kk} | {short(x)} -> {short(y)}')
        if '-k' not in a:
            r = f'{S}/t/{os.getpid()}-{name}-' + ('e' if ':' in t else t)
            assert os.path.realpath(r).startswith(os.path.realpath(S) + '/t/')
            shutil.rmtree(r)


if __name__ == '__main__':
    os.makedirs(S + '/res', exist_ok=True)
    main()
