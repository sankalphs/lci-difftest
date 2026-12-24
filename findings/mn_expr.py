"""MN: random expressions, each evaluated in many places of one workflow; all places have to give one value.
   python3 findings/mn_expr.py <new fixture> <seed> [expressions per job] [jobs]       then lci (findings/mn_try.py) or harness/linux_host.py all <fixture>
A job prints `DIFF::<job>.<n>=<value>`, and `DIFF::<job>.<n>.<place>=<value>` only for a place whose value is another one."""
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, seed = sys.argv[1], int(sys.argv[2])
N = int(sys.argv[3]) if len(sys.argv) > 3 else 40
J = int(sys.argv[4]) if len(sys.argv) > 4 else 6
r = random.Random(seed)
STR = ['', 'a', 'A', 'abc', 'true', 'false', '0', '1', '-1', '1.0', '0x10', '1e3', ' 1 ', 'NaN', 'Infinity', 'null', 'é', 'É', 'ß', 'x y', "it''s", '{0}', '{{}}', 'push', 'PUSH', 'refs/heads', '[1]', '{"a":1}', '"q"', 'a,b', '日本', '%', '\\', '\\n', '$HOME', '`x`', '<&>', '.5', '+1', '0o17', '0b1', '1_0', '-0', '08', 'İ', 'ı', 'K', 'ſ']
NUM = ['0', '1', '2', '-1', '1.5', '-0.5', '1e3', '0x1F', '0.1', '1e21', '1e-7', '100000000000000000000', '-0', '1.10', '3.0', '0o17', '123456789.125', '9007199254740993', '.5', '5e-324', '1e308', '+7']
SC = ['github.event_name', 'github.ref_type', 'github.actor.x', 'github.event.nope', 'github.event.deleted', 'github.event.created', 'github.run_attempt', 'needs.p.outputs.s', 'needs.p.outputs.n', 'needs.p.outputs.e', 'needs.p.outputs.nope', 'needs.p.result', 'matrix.s', 'matrix.n', 'matrix.b', 'matrix.z', 'matrix.o.k', 'matrix.o.nope.x',
      'matrix.a[0]', 'matrix.a[1]', 'matrix.a[9]', 'matrix.a[-1]', "matrix['s']", "matrix.o['K']", 'strategy.job-index', 'strategy.job-total', 'strategy.fail-fast', 'matrix.o.l[1].m', 'matrix.f', 'matrix.a[1.9]', "matrix.a['1']", 'matrix.a[true]', "github['event_name']", 'needs.p.outputs[matrix.sk]', 'matrix.o[matrix.sk]', 'fromJSON(needs.p.outputs.j).v', "fromJSON(needs.p.outputs.j)['w']['x']", 'fromJSON(needs.p.outputs.j).l[0]']
AR = ['matrix.a', 'matrix.o.l', 'matrix.o.l.*.m', 'matrix.o.*', "fromJSON('[1,\"2\",null,true,[3],{\"m\":4}]')", 'fromJSON(needs.p.outputs.j).l', 'needs.*.result', 'needs.*.outputs.s', "fromJSON('[]')", 'matrix.o.l.*.nope', 'matrix.o.l[*].m', 'github.event.commits.*.distinct', "fromJSON('[{\"m\":[1,2]},{\"m\":[3]}]').*.m"]
OB = ['matrix.o', 'fromJSON(needs.p.outputs.j)', "fromJSON('{\"b\":1,\"a\":{\"c\":[]},\"B\":2}')", 'needs.p.outputs', "fromJSON('{}')"]


def sc(d):
    """a scalar expression"""
    q = r.random()
    if d <= 0 or q < .18:
        return r.choice([lambda: "'" + r.choice(STR) + "'", lambda: r.choice(NUM), lambda: r.choice(SC), lambda: r.choice(SC), lambda: r.choice(['true', 'false', 'null'])])()
    if q < .36:
        return f'{at(d - 1)} {r.choice(["==", "!=", "<", "<=", ">", ">="])} {at(d - 1)}'
    if q < .54:
        return f'{at(d - 1)} {r.choice(["&&", "||"])} {at(d - 1)}'
    if q < .60:
        return '!' + at(d - 1)
    if q < .67:
        a = r.choice([ar(d - 1), sc(d - 1)])
        return f'contains({a}, {sc(d - 1)})'
    if q < .72:
        return f'{r.choice(["startsWith", "endsWith"])}({sc(d - 1)}, {sc(d - 1)})'
    if q < .80:
        n = r.randint(1, 3)
        t = ''.join(r.choice(['{%d}' % r.randrange(n), '-', 'x', '{{', '}}', ' ', 'é', '%', "''"]) for _ in range(r.randint(1, 5)))
        return f"format('{t}', {', '.join(r.choice([sc(d - 1), sc(d - 1), ar(0), r.choice(OB)]) for _ in range(n))})"
    if q < .86:
        return f'join({r.choice([ar(d - 1), sc(d - 1)])}' + (f', {sc(d - 1)})' if r.random() < .7 else ')')
    if q < .92:
        return f'toJSON({r.choice([sc(d - 1), ar(d - 1), r.choice(OB)])})'
    if q < .96:
        return f'case(!!{at(d - 1)}, {sc(d - 1)}, ' + (f'!{at(d - 1)}, {sc(d - 1)}, ' if r.random() < .4 else '') + f'{sc(d - 1)})'
    return f'fromJSON(toJSON({sc(d - 1)}))'


def ar(d):
    return r.choice(AR)


def at(d):
    e = sc(d)
    return e if r.random() < .15 and ' ' not in e else '(' + e + ')'


def x(e):
    return '${{ ' + e + ' }}'


PLACES = {'b': lambda e: x(f"format('{{0}}', {e})"), 'c': lambda e: x(f'fromJSON(toJSON({e}))'), 'd': lambda e: x(f"case(true, {e}, 'no')"), 'e': lambda e: '<' + x(e) + '>', 'f': lambda e: x(f'({e}) || ({e})'), 'g': lambda e: x(f"fromJSON(format('[{{0}}]', toJSON({e})))[0]"), 'h': lambda e: x(f"join({e}, '?')")}
SHOW = """import json, os
e = os.environ
for i in range(%d):
    v = e.get(f'A{i}', '')
    print(f'DIFF::%s.{i:02}=' + json.dumps(v))
    for p in %r + ['j', 'w', 'n', 'm', 't']:
        w = e.get(f'{p.upper()}{i}')
        if w is None and p in 'jwnmt':
            continue
        w = w or ''
        if p == 'e':
            w = w[1:-1]
        if p == 't':
            v = 'true' if e[f'T{i}'] == 'true' else 'false'
            w = 'true' if f'<{i}>' in e.get('IFL', '') else 'false'
        if w != v:
            print(f'DIFF::%s.{i:02}.{p}=' + json.dumps(w))
"""
MX = {'include': [{'s': 'a b', 'n': 7, 'b': False, 'z': None, 'f': 1.50, 'sk': 's', 'a': ['x', 2, None], 'o': {'k': 'v', 's': 'os', 'l': [{'m': 1}, {'m': 'zwei', 'q': []}, 3]}}]}
d = {'name': fx, 'on': 'push', 'jobs': {'p': {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'outputs': {'s': 'str é', 'n': '42', 'e': '${{ null }}', 'j': '{"v":1.0,"w":{"x":"<y>"},"l":["l0",{"m":5}]}'}, 'steps': [{'run': 'true'}]}}}
for j in range(J):
    es = [sc(r.choice([1, 2, 2, 3])) for _ in range(N)]
    jid = f'j{j}'
    base = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'needs': 'p', 'strategy': {'matrix': MX}}
    env = {f'A{i}': x(e) for i, e in enumerate(es)}
    for p, f in PLACES.items():
        env.update({f'{p.upper()}{i}': f(e) for i, e in enumerate(es)})
    st = []
    ifs = ''
    env.update({f'T{i}': x(f'!!({e})') for i, e in enumerate(es)})
    for i, e in enumerate(es):
        st.append({'if': x(f'!!({e})') if i % 3 == 0 else (f'({e}) && true' if i % 3 == 1 or e[0] in "'!" else e), 'shell': 'bash', 'run': f'echo "IFL=$IFL<{i}>" >> "$GITHUB_ENV"', 'name': f'if{i}'})
    st.append({'uses': './.github/actions/p', 'name': 'p', 'with': {f'n{i}': x(e) for i, e in enumerate(es)}})
    st.append({'name': 'run', 'shell': 'bash', 'run': ''.join(f"{{ echo 'W{i}<<__Q'; cat <<'__R'\n{x(e)}\n__R\necho __Q; }} >> \"$GITHUB_ENV\"\n" for i, e in enumerate(es))})
    # script text and GITHUB_ENV keep the value; the environment block is split in two for its size
    show = SHOW % (N, jid, list(PLACES), jid)
    st.append({'name': 'show', 'shell': 'python', 'env': env, 'run': show})
    job = {**base, 'env': {f'J{i}': x(e) for i, e in enumerate(es)}, 'outputs': {f'o{i}': x(e) for i, e in enumerate(es)}, 'steps': [{'uses': 'actions/checkout@v6'}] + st}
    d['jobs'][jid] = job
    d['jobs'][jid + 'n'] = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5, 'needs': jid, 'steps': [{'name': 'out', 'shell': 'python', 'env': {'N': '${{ toJSON(needs) }}'}, 'run': "import json, os\nfor k, v in sorted(json.loads(os.environ['N'])['%s']['outputs'].items()):\n    print('DIFF::%s.' + k + '=' + json.dumps(v))\n" % (jid, jid)}]}
F = f'{ROOT}/fixtures/{fx}'
os.makedirs(F + '/.github/workflows', exist_ok=True)
os.makedirs(F + '/.github/actions/p', exist_ok=True)
json.dump(d, open(F + '/.github/workflows/ex.yml', 'w'), indent=1, ensure_ascii=False)
json.dump({'name': 'p', 'description': 'x', 'inputs': {f'n{i}': {'description': 'x'} for i in range(N)}, 'runs': {'using': 'composite', 'steps': [{'shell': 'bash', 'env': {f'V{i}': '${{ inputs.n%d }}' % i for i in range(N)}, 'run': ''.join(f'{{ echo "N{i}<<__Q"; printf "%s\\n" "$V{i}"; echo __Q; }} >> "$GITHUB_ENV"\n' for i in range(N))}]}},
          open(F + '/.github/actions/p/action.yml', 'w'), indent=1)
