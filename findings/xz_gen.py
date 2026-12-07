"""XZ: differential fuzz of expression builtin functions and value formatting (lci vs GitHub).

  python findings/xz_gen.py fuzz <n>    write fixtures/xz-fuzz<n> (ubuntu-latest only, several workflow files)

Values come from literals, fromJSON, env, steps.*.outputs, matrix, needs, github.event, strategy,
runner, job. Safe cases: 30 per step env, printed as DIFF::<id>=<toJSON(expr)>.
Kinds: safe (toJSON), hex (raw value as hex bytes), keys (sorted top-level keys of toJSON(expr)),
risky (one step each, continue-on-error, if: always()).
Cases listed in findings/xz_skip.json (id -> new kind) are moved after a local pre-pass.
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WF_ENV = {'S': 'Hello', 'N': '42', 'F': '1.50', 'E': '', 'J': '["a","B",1,null,true]', 'O': '{"b":1,"A":2}',
          'T': 'x{0}y', 'TB': '{0:x}', 'SP': ' 1 ', 'HX': '0x10', 'NEG': '-1', 'BIGS': '12345678901234567890',
          'TRU': 'true', 'NUL': 'null', 'ARRS': '[[1,2],{"a":1},null,true,1.5,1e21,"s"]'}
# step o outputs (strings)
OUTS = {'s': 'Hello', 'n': '42', 'f': '1.50', 'e': '', 'j': '["a","B",1,null,true]', 'o': '{"b":1,"A":2}',
        't': 'x{0}y', 'sp': ' 1 ', 'hx': '0x10', 'Mixed': 'MiXed'}
MATRIX = ['n: [42]', 'f: [1.5]', 'b: [true]', 'z: [0]', 's: [Hello]', "t: ['x{0}y']",
          'arr: [[1, "x", null, true]]', 'obj: [{k: v, N: 2}]', 'neg: [-1]', 'fl: [0.1]']

PRINT = r'''for k in $(compgen -e | grep -E '^Z[DHK]_' | sort); do
  v="${!k}"
  if [[ $k == ZH_* ]]; then v="$(printf %s "$v" | od -An -tx1 | tr -d ' \n')";
  elif [[ $k == ZK_* ]]; then v="$(printf %s "$v" | { grep -oE '^  "[^"]+"' || true; } | tr -d ' "' | sort | paste -sd, -)";
  else v="${v//\\/\\\\}"; v="${v//$'\n'/\\n}"; v="${v//$'\r'/\\r}"; fi
  printf 'DIFF::%s=%s\n' "${k#Z?_}" "$v"
done
'''

cases = {}  # id -> (group, kind, expr)


def add(prefix, group, kind, exprs):
    for i, e in enumerate(exprs):
        cid = f'{prefix}{i:03d}'
        assert cid not in cases, cid
        cases[cid] = (group, kind, e)


# ---------------- typed values by source ----------------
STRS = ["'Hello'", 'env.S', 'steps.o.outputs.s', 'matrix.s', 'needs.p.outputs.s', "fromJSON('\"Hello\"')",
        'runner.os', 'job.status', 'github.event_name', 'steps.o.outcome', 'needs.p.result', 'steps.o.outputs.Mixed',
        'steps.o.outputs.MIXED']
NUMS = ['42', 'env.N', 'steps.o.outputs.n', 'matrix.n', 'needs.p.outputs.n', "fromJSON('42')", '1.5', 'env.F',
        'steps.o.outputs.f', 'matrix.f', 'matrix.z', 'matrix.neg', 'matrix.fl', 'strategy.job-index',
        'strategy.job-total', 'env.SP', 'steps.o.outputs.sp', 'env.HX', 'steps.o.outputs.hx', 'env.NEG',
        'env.BIGS', "fromJSON(env.BIGS)", "fromJSON(env.F)", "fromJSON(steps.o.outputs.f)", 'fromJSON(matrix.fl)']
BOOLS = ['true', 'false', 'matrix.b', 'github.event.forced', 'github.event.created', 'github.event.deleted',
         'github.event.repository.private', 'github.event.repository.fork', 'strategy.fail-fast', 'env.TRU',
         'fromJSON(env.TRU)', 'fromJSON(matrix.b)']
NULLS = ['null', 'github.event.base_ref', 'env.NOPE', 'steps.o.outputs.nope', 'matrix.nope', 'needs.p.outputs.nope',
         'env.E', 'steps.o.outputs.e', 'env.NUL', 'fromJSON(env.NUL)', 'vars.NOPE', 'inputs.nope']
ARRS = ["fromJSON(env.J)", 'matrix.arr', 'fromJSON(steps.o.outputs.j)', 'fromJSON(needs.p.outputs.j)',
        'github.event.repository.topics', 'needs.*.result', 'steps.*.outcome', 'steps.*.outputs.s',
        'needs.*.outputs.s', "fromJSON(env.ARRS)", "fromJSON('[]')", 'matrix.arr.*', 'github.event.commits.*.distinct']
OBJS = ['fromJSON(env.O)', 'matrix.obj', 'fromJSON(steps.o.outputs.o)', 'github.event.repository.owner', 'github',
        'runner', 'job', 'steps', 'strategy', 'matrix', 'env', 'needs', 'needs.p', 'steps.o', 'steps.o.outputs',
        'needs.p.outputs', 'vars', 'inputs', 'github.event', "fromJSON('{}')"]
PRIMS = STRS + NUMS + BOOLS + NULLS
ALL = PRIMS + ARRS + OBJS

# probes: types and values of the raw sources
add('P', 'probe', 'safe', [v for v in PRIMS + ARRS if not v.startswith('github.event.commits')] +
    ['github.event.repository.owner.type', "toJSON(github.event.repository.owner) != ''"])
add('Q', 'probe', 'keys', OBJS)
for _c in [c for c in cases if c.startswith('Q')]:
    cases[_c] = ('probe', 'riskykeys', cases[_c][2])

# ---------------- contains / startsWith / endsWith ----------------
NEEDLES = ["'ell'", "'ELL'", "'he'", "'LO'", "''", "'4'", "'42'", '42', "'2'", "'1.5'", '1.5', "'.5'", "'1.50'",
           "'true'", 'true', "'TRUE'", "'false'", 'false', "'null'", 'null', "'x'", "'B'", "'b'", '1', "'success'",
           "'SUCCESS'", "'linux'", "'Object'", "'Array'", "'a'", "'push'", '0', "'0'", "'v'", "fromJSON('[]')",
           "fromJSON('{}')", 'env.S', 'matrix.n', 'steps.o.outputs.n', "'mixed'", "' 1 '", "'0x10'", '16', '-1',
           "'E+19'", "'1.23456789012346E+19'", "'12345678901234567890'"]
SHORT = ["'ell'", "'LO'", "''", "'4'", "'2'", '42', "'.5'", '1.5', "'true'", 'true', "'e'", "'null'", 'null',
         "'Object'", "'Array'", "fromJSON('[]')", "'0'", '0', "'mixed'", "' '", '-1', "'1'"]
add('C', 'contains', 'safe', [f'contains({h}, {n})' for h in PRIMS + ARRS for n in NEEDLES] +
    [f'contains({h}, {n})' for h in OBJS for n in SHORT[:6] + SHORT[13:16]])
add('S', 'starts', 'safe', [f'startsWith({h}, {n})' for h in PRIMS + ARRS[:3] + OBJS[:3] for n in SHORT] +
    [f'endsWith({h}, {n})' for h in PRIMS + ARRS[:3] + OBJS[:3] for n in SHORT])

# ---------------- join ----------------
SEPS = [None, "''", "', '", "'|||'", '1', '1.5', 'true', 'null', 'env.S', 'matrix.n', 'matrix.b', 'matrix.arr',
        'matrix.obj', "fromJSON('[]')", 'github', 'steps.o.outputs.s', 'env.E', 'matrix.fl', 'fromJSON(env.BIGS)']
JOINA = ARRS + ['env.S', 'matrix.n', 'matrix.b', 'null', 'matrix.obj', 'github.event.repository.owner', 'github',
                'runner', 'steps.o.outputs', 'env.J', 'matrix.fl', "fromJSON('[0.1,1e-7,1e21,123456789012345678]')",
                "fromJSON('[\"\",\"\"]')", "fromJSON('[[],{}]')"]
add('J', 'join', 'safe', [f'join({a})' if s is None else f'join({a}, {s})' for a in JOINA for s in SEPS])

# ---------------- format ----------------
FMT = [f"format('<{{0}}>', {v})" for v in ALL]
FMT += [f"format('{{1}}|{{0}}', {a}, {b})" for a, b in zip(ALL, ALL[7:] + ALL[:7])]
FMT += [f"format({t}, 'Q')" for t in ['env.T', 'steps.o.outputs.t', 'matrix.t', "fromJSON('\"x{0}y\"')"]]
FMT += [f"format({t})" for t in ['matrix.n', 'matrix.f', 'matrix.b', 'matrix.arr', 'matrix.obj', 'github', 'null',
                                  'env.S', 'steps.o.outputs.f', 'matrix.fl', 'fromJSON(env.BIGS)', 'env.E']]
FMT += [f"format({t}, 1)" for t in ['matrix.n', 'matrix.arr', 'matrix.obj', 'github', 'null', 'true', '1.5']]
FMT += ["format('{0}{1}{2}{3}{4}{5}{6}{7}{8}{9}{10}', matrix.n, matrix.f, matrix.b, matrix.s, matrix.arr, "
        "matrix.obj, env.N, steps.o.outputs.n, needs.p.outputs.n, github.event.forced, github.event.base_ref)",
        "format('{0}', format('{0}', format('{0}', matrix.obj)))", "format('{0}', toJSON(matrix.obj))",
        "format('{0}', join(matrix.arr))", "format('{{{0}}}', matrix.n)", "format('}}{0}{{', matrix.s)",
        "format('{0}{0}{0}', steps.o.outputs.t)", "format('{0}', '{0}')", "format(steps.o.outputs.t, steps.o.outputs.t)",
        "format('{0}', 'it''s')", "format('a''{0}''b', 'x')", "format('{0}', fromJSON('\"\\\\\"'))"]
add('M', 'format', 'safe', FMT)
# format that may fail at run time (one step each)
add('N', 'formatr', 'risky', [
    'format(env.TB, 1)', "format(env.T)", "format(steps.o.outputs.t)", "format(matrix.t)",
    "format('{0:x}', matrix.n)", "format('{0,5}', matrix.n)", "format('{0:}', matrix.n)", "format('{0:}', matrix.obj)",
    "format('{0:}', null)", "format('{0:D2}', matrix.arr)", "format('{0:}}}', 1)", "format('{0::}', 1)",
    "format('{1}', matrix.n)", "format('{0}{1}', matrix.n)", "format(env.T, steps.nope.outputs.x)",
    "format('{10}', 0,1,2,3,4,5,6,7,8,9,'ten')", "format('{255}', 1)", "format('{256}', 1)",
    "format('{0}', fromJSON('bad'))", "format('{1}', fromJSON('bad'), 2)", "format('{0}', 1, fromJSON('bad'))",
    "format('{0:}', fromJSON('bad'))", "format('{0', 1)", "format('0}', 1)", "format('{}', 1)", "format('{ 0}', 1)",
    "format('{0 }', 1)", "format('{+0}', 1)", "format('{-0}', 1)", "format('{0x0}', 1)", "format('{00}', 1)",
    "format('{01}', 'a', 'b')", "format('{0}{', 1)", "format('}{0}', 1)", "format('{{0}', 1)", "format('{0}}', 1)",
    "format('{0:{{}}}', 1)", "format('{0}', matrix.nope.x)",
])

# ---------------- toJSON ----------------
add('T', 'tojson', 'safe', [v for v in PRIMS + ARRS + OBJS[:4] + ["fromJSON('{}')"]] + [
    "fromJSON('[1e21,1e-7,-1e-7,1.0,0.1,100,1e15,1e16,123456789012345678,0.30000000000000004,5e-324]')",
    "fromJSON('{\"x\":[{\"y\":{\"z\":[]}},{}],\"w\":{\"v\":[[],[{}]]}}')",
    "fromJSON('\"<>&''\\\\/\"')","fromJSON('\"\\u007f\\u0080\\u009f\\u00a0\\u00ad\"')",
    "fromJSON('\"\\u2028\\u2029\"')", "fromJSON('\"\\ud83d\\ude00\\u00e9\"')", "fromJSON('\"\\u001b[0m\"')",
    "fromJSON('{\"\\u2028\":\"k\"}')", "fromJSON('{\"<a>\":\"&\"}')", "fromJSON('{\"a\\\"b\":\"\\t\"}')",
    "toJSON(matrix.obj)", "toJSON(fromJSON(env.O))", "toJSON(toJSON(matrix.arr))", "toJSON(steps.*.outcome)",
    "fromJSON(toJSON(matrix.obj))", "fromJSON(toJSON(matrix))", "fromJSON(toJSON(steps.o))",
    "matrix.obj.k", "matrix.obj.K", "matrix.obj['n']", "matrix.arr[0]", "matrix.arr['0']", "matrix.arr[1.5]",
    "matrix.arr[-1]", "matrix.arr[9]", "matrix.obj.*", "matrix.s[0]", "matrix.n.x", "matrix.arr.*.x",
    "steps.o.outputs.j[0]", "fromJSON(steps.o.outputs.j)[1]", "fromJSON(steps.o.outputs.o).a",
    "fromJSON(steps.o.outputs.o).*", "steps.o.outputs.*", "steps.*.outputs.*", "needs.*.outputs.*",
    "needs.p.outputs.*", "needs.*.outputs.n", "steps.*.outputs.n", "steps.*.conclusion", "needs.*.result",
    "github.event.repository.owner.*.x", "github.event.commits.*.nope", "env.*.x", "runner.*.x",
    "github.event.repository.owner.LOGIN == github.event.repository.owner.login",
    "github.event.repository.owner['TYPE']", "github.event.forced[0]", "github.event.base_ref.x",
    "fromJSON(env.J)[fromJSON(steps.o.outputs.n)]", "fromJSON(env.J)[steps.o.outputs.sp]",
    "fromJSON(env.J)[matrix.fl]", "fromJSON(env.J)[matrix.b]", "fromJSON(env.J)[env.HX]",
    "fromJSON(env.O)[steps.o.outputs.Mixed]", "matrix['obj']['K']", "matrix.ARR[0]", "MATRIX.obj.N",
])

# ---------------- compares with source values ----------------
OPS = ["== 42", "== '42'", "== 1.5", "== 'hello'", "== true", "== null", "== ''", "== 0", "< 'b'", "> 41",
       "== fromJSON('[]')", "== 'Array'", "== 'Object'", "== 1", "== 16", "== -1"]
add('K', 'cmp', 'safe', [f'{v} {o}' for v in PRIMS + ARRS[:3] + OBJS[:3] for o in OPS])

# ---------------- fromJSON of source values ----------------
add('F', 'fromjson', 'safe', [f'fromJSON({v})' for v in
                               ['env.N', 'env.F', 'env.J', 'env.O', 'env.TRU', 'env.NUL', 'env.SP', 'env.NEG',
                                'env.BIGS', 'env.ARRS', 'steps.o.outputs.n', 'steps.o.outputs.j', 'steps.o.outputs.o',
                                'steps.o.outputs.sp', 'matrix.n', 'matrix.f', 'matrix.b', 'matrix.z', 'matrix.neg',
                                'matrix.fl', 'needs.p.outputs.j', 'needs.p.outputs.n', 'github.event.forced',
                                'strategy.job-index', 'strategy.fail-fast', 'true', '1.5', '0', '-1']])
add('R', 'fromjsonr', 'risky', [f'fromJSON({v})' for v in
                                ['env.S', 'env.E', 'env.HX', 'env.T', 'steps.o.outputs.s', 'steps.o.outputs.e',
                                 'matrix.s', 'matrix.arr', 'matrix.obj', 'null', 'github.event.base_ref', 'env.NOPE',
                                 'runner.os', 'github', 'needs.p.outputs.s']])


def printable(c):
    o = ord(c)
    return c in '\t\n\r' or 0x20 <= o <= 0x7e or 0xa0 <= o <= 0xd7ff or 0xe000 <= o <= 0xfffd or o >= 0x10000


def q(s):
    out = json.dumps(s, ensure_ascii=False)
    return ''.join(c if printable(c) else '\\u%04x' % ord(c) for c in out)


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def head(name):
    lines = [f'name: {name}', 'on: push', 'env:'] + [f'  {k}: {q(v)}' for k, v in WF_ENV.items()]
    lines += ['jobs:', '  p:', '    runs-on: ubuntu-latest', '    outputs:',
              '      s: ${{ steps.w.outputs.s }}', '      n: ${{ steps.w.outputs.n }}', '      j: ${{ steps.w.outputs.j }}',
              '    steps:', '      - id: w', '        shell: bash',
              '        run: printf \'%s\\n\' "s=Hello" "n=42" "j=[\\"x\\",2]" >> "$GITHUB_OUTPUT"']
    lines += ['  m:', '    name: m', '    needs: p', '    runs-on: ubuntu-latest', '    strategy:', '      matrix:']
    lines += ['        ' + m for m in MATRIX]
    outs = ''.join(f'{k}={v}\n' for k, v in OUTS.items())
    lines += ['    steps:', '      - id: o', '        shell: bash', '        env:', f'          OUTS: {q(outs)}',
              '        run: printf %s "$OUTS" >> "$GITHUB_OUTPUT"']
    return lines


def env_entry(cid, kind, e):
    if kind in ('safe', 'risky'):
        return f'ZD_{cid}', '${{ toJSON(' + e + ') }}'
    if kind == 'hex':
        return f'ZH_{cid}', '${{ ' + e + ' }}'
    if kind in ('keys', 'riskykeys'):
        return f'ZK_{cid}', '${{ toJSON(' + e + ') }}'
    raise ValueError(kind)


def step(lines, entries, name, risky=False):
    lines += [f'      - name: {name}', '        if: always()', '        shell: bash']
    if risky:
        lines += ['        continue-on-error: true']
    lines += ['        env:'] + [f'          {k}: {q(v)}' for k, v in entries]
    lines += ['        run: |'] + ['          ' + ln for ln in PRINT.splitlines()]


def fuzz(n):
    fz = os.path.join(ROOT, 'fixtures', f'xz-fuzz{n}')
    shutil.rmtree(fz, ignore_errors=True)
    skip = {}
    sk = os.path.join(ROOT, 'findings', 'xz_skip.json')
    if os.path.exists(sk):
        skip = json.load(open(sk, encoding='utf-8'))
    groups = {}
    for cid, (g, k, e) in cases.items():
        k = skip.get(cid, k)
        if k == 'drop':
            continue
        groups.setdefault(g, []).append((cid, k, e))
    total = 0
    for g, sel in groups.items():
        lines = head(g)
        batch = [c for c in sel if not c[1].startswith('risky')]
        for i in range(0, len(batch), 30):
            chunk = batch[i:i + 30]
            step(lines, [env_entry(c, k, e) for c, k, e in chunk], f'{chunk[0][0]}-{chunk[-1][0]}')
        for c, k, e in sel:
            if k.startswith('risky'):
                step(lines, [env_entry(c, k, e)], c, risky=True)
        lines += ['      - name: after', '        if: always()', '        shell: bash', f'        run: echo "DIFF::after_{g}=ok"']
        write(os.path.join(fz, '.github', 'workflows', g + '.yml'), lines)
        total += len(sel)
    write(os.path.join(fz, 'README.md'), ['xz expression function fuzz'])
    with open(os.path.join(ROOT, 'findings', 'xz_cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print('cases', total, 'files', len(groups), {g: len(s) for g, s in groups.items()})


if __name__ == '__main__':
    {'fuzz': fuzz}[sys.argv[1]](*sys.argv[2:])
