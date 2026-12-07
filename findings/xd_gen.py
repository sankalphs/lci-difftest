"""XD: differential fuzz of the expression language (lci vs GitHub).

  python findings/xd_gen.py <round>      write fixtures/xd-fuzz<round> (safe + risky cases)
                                         and fixtures/xd-load<round> (one file per load-risky case)

Safe cases: 12 per step env, printed as DIFF::<id>=<toJSON(expr)> (newlines as \\n).
H* cases print the hex bytes of the value (non-ASCII results).
Risky cases (may fail at run time): one step each, if: always(), continue-on-error.
Load cases: one workflow file each (GitHub refuses a whole file on a load error; #49 in lci).
Cases listed in SKIP (by id) are left out (moved after a local pre-pass).
"""
import json, os, random, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DOC = ('{"n":5,"s":"Hello","z":null,"t":true,"arr":[1,"two",null,true,{"k":"v"}],'
       '"obj":{"Key":"val","a-b":1,"a.b":2,"":3,"*":4,"0":5,"1.5":6,"true":7,"null":8,"a b":9},'
       '"objs":[{"name":"x","v":1},{"name":"y"},{"Name":"z","v":[1,2]}],'
       '"nested":{"p":{"q":{"r":[10,20]}}},"f":0.30000000000000004,"fl":[1.0,2.50,1e21,1e-7]}')
DOCBIG = '{"big":12345678901234567890,"i64":9223372036854775807,"p53":9007199254740993}'

HF = "hashFiles('nope-xd/**')"  # '' and not evaluated by lci's rewrites (skipEval)

PRINT = r'''for k in $(compgen -e | grep -E '^X[DH]_' | sort); do
  v="${!k}"
  if [[ $k == XH_* ]]; then v="$(printf %s "$v" | od -An -tx1 | tr -d ' \n')"; else
  v="${v//\\/\\\\}"; v="${v//$'\n'/\\n}"; v="${v//$'\r'/\\r}"; fi
  printf 'DIFF::%s=%s\n' "${k#X?_}" "$v"
done
'''

cases = {}  # id -> (kind, expr) ; kind: safe | hex | interp | risky | load | loadi


def add(prefix, kind, exprs):
    for i, e in enumerate(exprs):
        cases[f'{prefix}{i:03d}'] = (kind, e)


# ---------------- literals ----------------
add('L', 'safe', [
    '0x1F', '0xff', '0x0', '0x7FFFFFFF', '0xFFFFFFFF', '0x100000000', '1e3', '1e-3', '1.5e2', '2.5E-3',
    '0.1', '1.0', '1.50', '100', '-1', '-1.5', '-0.0', '100000000000000000000', '1e21', '1e15', '1e16',
    '123456789012345678', '0.000001', '0.0000001', '1e-7', '1.7976931348623157e308', '5e-324',
    '2147483647', '2147483648', '-2147483649', '9007199254740993', '3.14159265358979323846',
    '0.30000000000000004', '1e308', '123.456', '1.23456789012345678', '999999999999999', '9999999999999999',
    "''", "'a''b'", "''''", "'it''s'", "' '", "'\\n'", "'{0}'", "'$x'", "'\"'",
    'null', 'true', 'false', '(1)', '((((((((((1))))))))))', '(((true)))', "('x')",
])
add('H', 'hex', [
    "'é'", "'日本'", "'😀'", "'\u00a0'", "'\u2028'", "'Straße'", "'İ'", "'ǅ'",
    "toJSON('é')", "toJSON('😀')", "toJSON('\u2028')", "toJSON('\u00a0')", "format('{0}', '😀')",
    "join(fromJSON('[\"é\",\"😀\"]'), 'ß')", "fromJSON('\"\\u00e9\"')", "fromJSON('\"\\ud83d\\ude00\"')",
    "toJSON(fromJSON('\"\\u0001\\u001f\\u007f\\u0080\\u00ad\"'))", "toJSON(fromJSON('\"\\u200b\\ufeff\\ufffe\"'))",
    "toJSON(fromJSON('\"\\ud800\"'))", "toJSON(fromJSON('\"\\u2029\\u0085\"'))",
])

# ---------------- equality / ordering across typed values ----------------
VALS = ["''", "'a'", "'A'", "'0'", "'1'", "'1.0'", "' 1 '", "'abc'", "'true'", "'TRUE'", "'false'", "'null'",
        "'0x10'", "'1e3'", "'.5'", "'5.'", "'-0'", "'Infinity'", "'-infinity'", "'NaN'", "'1,000'", "'(2)'",
        "'1 == 1'", "'github.run_attempt'", "'0b1'", "'\t2\n'", "'1e400'",
        '0', '1', '-1', '1.5', '0.1', '16', '1000', '2', 'true', 'false', 'null',
        "fromJSON('[]')", "fromJSON('{}')", "fromJSON('[1]')", "fromJSON('\"\"')", "fromJSON('0')",
        'fromJSON(env.DOC).n', 'fromJSON(env.DOC).s', 'fromJSON(env.DOC).z', 'fromJSON(env.DOC).arr',
        'fromJSON(env.DOC).missing', 'fromJSON(env.DOC).f', 'fromJSON(env.DOC).t',
        "(1 && 'x')", "(0 || '')", "format('{0}', 1)", "format('{0}', 1.5)", 'vars.NOPE', 'inputs.nope',
        "'_'", "'['", "'`'", "'^'", "'~'", "'Z'", "'z'"]
rnd = random.Random(20261207)
pairs = set()
while len(pairs) < 260:
    a, b = rnd.choice(VALS), rnd.choice(VALS)
    pairs.add((a, rnd.choice(['==', '!=', '<', '>', '<=', '>=']), b))
add('C', 'safe', [f'{a} {op} {b}' for a, op, b in sorted(pairs)])
# hand-picked: ordering, unicode case, precedence
add('O', 'safe', [
    "'a' < 'B'", "'B' < 'a'", "'Z' < 'a'", "'a' < 'aa'", "'10' < '9'", "'10' < 9", "1 < '2'", "null < 1",
    "null < 'a'", "true > false", "true > 0", "'a' <= 'A'", "'A' >= 'a'", "'abc' == 'ABC'", "'é' == 'É'",
    "'ß' == 'ẞ'", "'ß' == 'SS'", "'k' == 'K'", "'ı' == 'I'", "'İ' == 'i'", "'ſ' == 'S'", "'µ' == 'Μ'",
    "'ς' == 'Σ'", "'ǆ' == 'ǅ'", "'𐐨' == '𐐀'", "'ﬀ' == 'FF'", "'ǰ' == 'J̌'",
    "'😀' < 'ｚ'", "'ｚ' < '😀'", "'\ue000' < '😀'", "'😀' > '\uffff'", "'a😀' < 'a\uffef'", "'é' > 'z'",
    "'ä' < 'b'", "'Ä' < 'b'", "'ǅ' < 'ǆ'", "'ı' < 'j'", "'_' < 'a'", "'a' > '_'", "'[' < 'a'", "'{' > 'a'",
    "'' < 'a'", "'' < ' '", "'a' < 'a '", "'a\t' < 'a'",
    '0 == 1 < 2', '2 == 2 > 1', '1 < 2 < 3', '3 > 2 > 1', '1 == 1 == 1', '2 == 2 == 2', "'a' == 'a' == true",
    '1 != 2 != 3', '!1 == 0', '!0 == 1', '!1 == !0', '!1 < 1', "!'' == 1", '1 == 1 && 2', '1 && 2 || 3',
    '1 || 2 && 3', '0 && 2 || 3', '0 || 2 && 3', 'null || false', 'false || null', "'' && 'x'", "'' || 0",
    '(1 < 2) == true', '(1 < 2) == 1', '(1 < 2) == 2', "(1 < 2) == 'true'", "(1 < 2) == '1'",
    'false == 0 == true', 'null == false', "null == ''", 'null == 0', "null == 'null'", 'null != null',
    'fromJSON(env.DOC).z == null', 'fromJSON(env.DOC).missing == null', "fromJSON(env.DOC).missing == ''",
    'fromJSON(env.DOC).arr == fromJSON(env.DOC).arr', 'fromJSON(env.DOC) == fromJSON(env.DOC)',
    "fromJSON('[]') == fromJSON('[]')", "fromJSON('{}') != fromJSON('{}')", 'github == github', 'env == env',
    'github.event == github.event', 'runner == runner', 'strategy == strategy', 'vars == vars',
    "fromJSON('[1]') == 'Array'", "fromJSON('{}') == 'Object'", "fromJSON('[1]') == 1", "fromJSON('[]') == ''",
    "fromJSON('[]') == 0", "fromJSON('[]') != 0", "fromJSON('[]') < 1", "fromJSON('{}') > 0",
    "fromJSON('[]') == fromJSON('{}')", "fromJSON('[]') < fromJSON('[]')", "fromJSON('[]') >= fromJSON('[]')",
    "fromJSON('0.30000000000000004') == fromJSON('0.3')", "fromJSON('0.30000000000000004') == 0.3",
    'fromJSON(env.DOC).f == 0.3', 'fromJSON(env.DOC).f > 0.3', "fromJSON('1.0000000000000002') == 1",
    "fromJSON('1.0000000000000002') > 1", "'1.0000000000000002' == 1", "'0.30000000000000004' == 0.3",
    '0.30000000000000004 == 0.3', '0.30000000000000004 > 0.3', '1.0000000000000002 > 1',
    "fromJSON('9007199254740993') == 9007199254740992", "fromJSON('[0.1]')[0] == 0.1",
    "fromJSON('123456789012345678') == 123456789012345680", "fromJSON('1e21') == 1e21",
    "format('{0}', fromJSON('0.30000000000000004')) == '0.3'", "toJSON(0.30000000000000004) == '0.3'",
    "'' == ' '", "' ' == 0", "'\t' == 0", "'1e3' == 1000", "'1E3' == 1000", "'.5' == 0.5", "'5.' == 5",
    "'-0' == 0", "'Infinity' > 1e308", "'-Infinity' < 0", "'infinity' == 'INFINITY'", "'1e400' > 1",
    "'NaN' == 'NaN'", "'NaN' == 0", "'0x10' == 16", "'0X10' == 16", "'1,000' == 1000", "'$1' == 1",
    "'1 2' == 1", "'\t1\n' == 1", "' 0x10 ' == 16", "'1_0' == 10", "'١' == 1", "'１' == 1",
    "true == 'true'", "true == 'TRUE'", "true == 1", "true == '1'", "true == 2", "false == '0'",
    "false == ''", "false == 'false'", "true == fromJSON('[]')", "true == fromJSON('true')",
])
# operands that lci's rewrites skip (hashFiles / status calls): act's own compare and coercion
add('K', 'safe', [
    f"({HF} || '_') < 'a'", f"({HF} || 'a') > '_'", f"({HF} || 'abc') == 'ABC'", f"({HF} || 'é') == 'É'",
    f"({HF} || ' 1 ') == 1", f"({HF} || '0x10') == 16", f"({HF} || '(2)') == 2", f"({HF} || '1 == 1') == 1",
    f"({HF} || 'github.run_attempt') == 1", f"({HF} || '1e3') == 1000", f"({HF} || '.5') == 0.5",
    f"({HF} || 'true') == true", f"({HF} || '1') == true", f"({HF} || 'null') == null", f"{HF} == null",
    f"{HF} == 0", f"{HF} == false", f"{HF} == fromJSON('[]')", f"({HF} || 0.1) == 0.1", f"({HF} || 1.5) > 1",
    f"({HF} || '10') < '9'", f"({HF} || '10') < 9", f"({HF} || 'Infinity') > 1", f"({HF} || '1,000') == 1000",
    f"({HF} || fromJSON('[1]'))[0]", f"({HF} || fromJSON(env.DOC)).s", f"({HF} || fromJSON(env.DOC)).objs.*.name",
    f"{HF} || 'x'", f"{HF} && 'x'", f"!{HF}", f"format('{{0}}', {HF})", f"format('{{0}}|{{1}}', fromJSON('[1]'), {HF})",
    f"format('{{0}}|{{1}}', fromJSON('{{}}'), {HF})", f"format('{{0}}|{{1}}', 1.5, {HF})",
    f"format('{{0}}|{{1}}', 1e21, {HF})", f"format('{{0}}|{{1}}', true, {HF})", f"format('{{0}}|{{1}}', null, {HF})",
    f"join(fromJSON('[[1],2,null,true,1.5]'), {HF})", f"join(fromJSON('[{{}},1e21]'), {HF})",
    f"contains(fromJSON('[1,2]'), ({HF} || '1'))", f"contains(fromJSON('[\"A\"]'), ({HF} || 'a'))",
    f"contains(({HF} || 'Hello'), 'ELL')", f"startsWith(({HF} || 'Hello'), 'he')", f"endsWith(({HF} || 1.50), '5')",
    f"contains(fromJSON('[null]'), {HF})", f"contains(fromJSON('[0]'), {HF})", f"toJSON(({HF} || 1.0))",
    f"toJSON(({HF} || fromJSON('{{\"b\":1,\"a\":2}}')))", f"toJSON(({HF} || 1e21))", f"toJSON(({HF} || 0.1))",
    f"fromJSON(({HF} || '1.0'))", f"fromJSON(({HF} || '{{\"a\":1,\"a\":2}}')).a",
    "format('{0} hashfiles', fromJSON('[1]'))", "format('{0} hashFiles', 1e21)", "format('{0} hashFiles', null)",
    "join(fromJSON('[[1],2]'), 'hashFiles')", "contains(fromJSON('[1]'), '1hashfiles')",
    "('hashfiles' || 'x') == 'HASHFILES'", "('hashfiles_' < 'hashfilesa')",
])

# ---------------- logic / truthiness ----------------
add('B', 'safe', [
    "'' || 'x'", "0 || 'x'", "'a' && 'b'", "null && 'x'", "'0' && 1", "fromJSON('[]') && 1",
    "fromJSON('{}') || 2", "-0.0 || 1", "0.0 || 1", "'false' || 1", "!''", "!'0'", '!0', '!null', "!'[]'",
    "!fromJSON('[]')", "!fromJSON('{}')", "!!'x'", '!-0.0', '!(1==1)', '!!!0', "!' '", "!'false'", '!0.0',
    "!fromJSON('0')", "!fromJSON('\"\"')", "!fromJSON('null')", "!fromJSON('false')", '!fromJSON(env.DOC).z',
    '!fromJSON(env.DOC).missing', '!fromJSON(env.DOC).arr', '!github', '!env', '!vars', '!inputs', '!matrix',
    '!strategy', '!runner', '!job', '!steps', 'github && 1', 'env && 1', 'vars && 1', 'inputs && 1',
    'inputs || 2', 'steps && 1', 'job && 1', "vars.NOPE || 'd'", "inputs.nope || 'd'",
    "1 && 2 && 3 && 4 && 5 && 6 && 7 && 8 && 9 && 0 || 'last'",
    "0 || 0 || 0 || 0 || 0 || 0 || 0 || 0 || '' || null || 'end'",
    "(((1 && (2 || (3 && (4 || 5)))) && ((6))) || 7)", "!(!(!(!(!(1)))))",
    "false && fromJSON('bad')", "true || fromJSON('bad')", "false && format('{1}', 'a')",
    "true || format('{0}')", "null && toJSON(fromJSON('{bad'))", "'' && fromJSON('')", "0 && fromJSON('x').y",
    "false && join(fromJSON('[1]'), fromJSON('{'))", "1 == 2 && fromJSON('nope') == 1",
    "true || fromJSON('[1]')[0] == fromJSON('{')", "true || (fromJSON('x') && 1)",
    "(1 || fromJSON('x')) && 'ok'", "fromJSON('[1]')[0] || fromJSON('x')",
    "1.5 && 'x'", "'x' && 1.5", "1e21 || 0", "0.1 && 0.2", "fromJSON(env.DOC).f || 0", "fromJSON(env.DOC).arr || 0",
    "(1 == 1) && (2 == 2) && 'yes'", "1 == 1 && 2 == 2 || 3 == 4", "!1 && 'x' || 'y'",
])

# ---------------- property / index / filters ----------------
D = 'fromJSON(env.DOC)'
add('P', 'safe', [
    f'{D}.n', f'{D}.N', f"{D}['n']", f"{D}['N']", f'{D}.obj.key', f'{D}.OBJ.KEY', f"{D}.obj['KEY']",
    f'{D}.obj.a-b', f"{D}.obj['a-b']", f"{D}.obj['a.b']", f"{D}.obj['']", f"{D}.obj['*']", f"{D}.obj['0']",
    f'{D}.obj[0]', f'{D}.obj[1.5]', f"{D}.obj['1.5']", f'{D}.obj[true]', f'{D}.obj[null]', f"{D}.obj['a b']",
    f'{D}.arr[0]', f'{D}.arr[4].k', f'{D}.arr[5]', f'{D}.arr[-1]', f"{D}.arr['0']", f"{D}.arr['1']",
    f'{D}.arr[1.5]', f'{D}.arr[1.9]', f'{D}.arr[true]', f'{D}.arr[false]', f'{D}.arr[null]', f"{D}.arr['x']",
    f"{D}.arr[' 1 ']", f"{D}.arr['1.0']", f"{D}.arr['0x1']", f'{D}.arr[fromJSON(\'[]\')]', f'{D}.arr[-0.0]',
    f'{D}.arr[2147483648]', f'{D}.arr[1e300]', f'{D}.s[0]', f'{D}.s.length', f'{D}.n.x', f'{D}.z.x', f'{D}.z[0]',
    f'{D}.missing.x.y', f'{D}.t.x', f'{D}.objs.*.name', f'{D}.objs.*.v', f'{D}.objs.*.NAME', f'{D}.objs.*.v.*',
    f'{D}.objs.*.v[0]', f'{D}.objs.*.v.*.x', f'{D}.objs.*', f'{D}.objs.*.*', f'{D}.obj.*', f'{D}.nested.*.q.r',
    f'{D}.nested.*.*.r', f'{D}.nested.*.*.*', f'{D}.nested.*.*.r.*', f'{D}.nested.*.*.r[1]', f'{D}.arr.*',
    f'{D}.arr.*.k', f'{D}.s.*', f'{D}.n.*', f'{D}.z.*', f'{D}.missing.*', f'{D}.missing.*.x', f'{D}.*.p',
    f'{D}.*.q', f'{D}.*[0]', f'{D}.objs[0].name', f'{D}.objs.*.name[0]', f"{D}.objs.*['name']",
    f'{D}.objs[1].v', f'({D}.objs).*.name', f'({D}.objs.*.name)[1]', f'({D}.objs.*.name)[5]',
    f"fromJSON('[[1,2],[3]]').*[0]", f"fromJSON('[[1,2],[3]]').*.*", f"fromJSON('[[1,2],[3]]')[1][0]",
    f"fromJSON('[{{\"a\":[1,2]}},{{\"a\":[3]}}]').*.a.*", f"fromJSON('[{{\"a\":1}},{{\"b\":2}}]').*.a",
    f"fromJSON('[{{\"a\":null}},{{\"a\":2}}]').*.a", f"fromJSON('[1,[2]]').*.*", f"fromJSON('{{\"a\":[1]}}').*.*",
    f'{D}.objs.*.name == {D}.objs.*.name', f"contains({D}.objs.*.name, 'Y')", f"join({D}.objs.*.name, '+')",
    f"join({D}.objs.*.v)", f'{D}.objs.*.name[2]', f"!{D}.objs.*.missing", f"{D}.objs.*.missing == fromJSON('[]')",
    f"toJSON({D}.objs.*.missing)", f'{D}.fl', f'{D}.fl[2]', f'{D}.fl[3]',
    "github['event_name']", 'github.EVENT_NAME', "github['EVENT_NAME']", 'runner.OS == runner.os', 'RUNNER.os == runner.os',
    'matrix.os == matrix.OS', "strategy['job-index']", 'strategy.JOB-INDEX', 'strategy.fail-fast', 'job.STATUS',
    'steps.o.outputs.val', 'steps.O.outputs.VAL', "steps.o.outputs['Lower']", 'steps.o.conclusion', 'steps.o.OUTCOME',
    'steps.nope.outputs.x', 'steps.nope', "steps['o'].outputs.val", 'steps.o.outputs.missing', 'toJSON(vars)',
    'inputs', 'vars.NOPE', 'inputs.nope', 'github.event.nope', 'github.event.nope.x', 'env.NOPE', 'env.DOC2',
    'env.doc2', 'env.EMPTY', 'env.EMPTY == null', 'env.NOPE == null', "env.EMPTY == ''",
])

# ---------------- functions ----------------
add('F', 'safe', [
    "contains('Hello', 'ELL')", "contains('abc', '')", "contains('', '')", "contains(123, 2)", "contains(1.5, '.')",
    "contains(true, 'ru')", "contains(null, '')", "contains(null, 'null')", "contains(fromJSON('[1,2]'), '1')",
    "contains(fromJSON('[\"A\"]'), 'a')", "contains(fromJSON('[null]'), null)", "contains(fromJSON('[null]'), '')",
    "contains(fromJSON('[[1]]'), fromJSON('[1]'))", "contains(fromJSON('{\"a\":1}'), 'a')",
    "contains(fromJSON('[true]'), 'true')", "contains(fromJSON('[1]'), true)", "contains(fromJSON('[0]'), '')",
    "contains(fromJSON('[\"1.0\"]'), 1)", "contains(fromJSON('[\" 1 \"]'), 1)", "contains(fromJSON('[\"0x1\"]'), 1)",
    "contains(fromJSON('[]'), '')", "contains(fromJSON('[\"\"]'), null)", "contains(fromJSON('[\"\"]'), false)",
    "contains(fromJSON('[false]'), 0)", "contains(fromJSON('[\"a\",\"b\"]'), 'ab')", "contains('Array', fromJSON('[]'))",
    "contains('xObjectx', fromJSON('{}'))", "contains(fromJSON('[1.5]'), '1.50')", "contains(1e21, 'E+21')",
    "contains(0.1, '0.1')", "contains('İ', 'i')", "contains('ß', 's')", "contains('Straße', 'SSE')",
    "contains('ǅ', 'ǆ')", "contains('K', 'k')", "contains(fromJSON(env.DOC).arr, 'TWO')",
    "contains(fromJSON(env.DOC).arr, fromJSON(env.DOC).arr[4])", "contains(fromJSON(env.DOC).objs.*.name, 'z')",
    "startsWith('Hello','he')", "startsWith('', '')", "startsWith('a', '')", "startsWith(10, 1)", "startsWith(null, '')",
    "startsWith(true, 'T')", "endsWith(1.50, '5')", "endsWith(true, 'E')", "startsWith(fromJSON('[1]'), '')",
    "startsWith(fromJSON('[1]'), 'Arr')", "endsWith('a', fromJSON('{}'))", "startsWith('Object', fromJSON('{}'))",
    "endsWith(1e21, '21')", "startsWith(-1, '-')", "endsWith('é', 'É')", "startsWith('ǅx', 'Ǆ')",
    "format('{0}', 1.0)", "format('{0}', 0.1)", "format('{0}{1}{0}', 'a', 'b')", "format('{{0}}', 1)",
    "format('{{{0}}}', 1)", "format('}}{{')", "format('{0}', null)", "format('{0}', true)", "format('{0}', fromJSON('[1]'))",
    "format('{0}', fromJSON('{}'))", "format('{0}', 1e21)", "format('{0}', 123456789012345678)", "format('{0}', -0.0)",
    "format('a')", "format('', 1)", "format('{0}', '{1}', 'x')", "format(1, 2)", "format(1.5)", "format(true)",
    "format(null)", "format('{0}', 'x''y')", "format('{0}', fromJSON(env.DOC).f)", "format('{0}', 1e-7)",
    "format('{0}', 0.000001)", "format('{0}', 2147483648)", "format('{0}', 0xFF)", "format('{0}', 1e15)",
    "format('{0}', 1e16)", "format('{0}', 9007199254740993)", "format('{0}', 1.7976931348623157e308)",
    "format('{0}', 5e-324)", "format('{0}', fromJSON('1e300'))", "format('{0}', fromJSON(env.DOC).fl[3])",
    "format('{0}', fromJSON(env.DOC).objs.*.name)", "format('{0}{1}{2}{3}{4}{5}{6}{7}{8}{9}{10}', 0,1,2,3,4,5,6,7,8,9,'X')",
    "format('{00}', 'a')", "format('{1}{0}', 'a', 'b')", "format('{0}', 'a', 'unused')", "FORMAT('{0}', 1)",
    "format('{0}', format('{0}', '{0}'))", "format('x{0}', 'y') == 'XY'",
    "join(fromJSON('[1,2]'))", "join(fromJSON('[1,2]'), '')", "join('abc', '-')", "join(1, '-')", "join(null, '-')",
    "join(fromJSON('[[1,2],3]'))", "join(fromJSON('[null,true,1.5]'), '|')", "join(fromJSON('[]'))",
    "join(fromJSON('{\"a\":1}'))", "join(fromJSON('[1,2]'), null)", "join(fromJSON('[1,2]'), 1)",
    "join(fromJSON('[1,2]'), true)", "join(fromJSON('[1,2]'), fromJSON('[0]'))", "join(fromJSON('[1,2]'), 1.5)",
    "join(fromJSON('[1e21,0.1,-0.0]'), ' ')", "join(fromJSON('[{},[]]'))", "join(true)", "join(1.5)",
    "join(fromJSON('[\"a\"]'), 'zz')", "join(fromJSON('[\"\"]'), 'x')", "join(fromJSON('[\"\",\"\"]'), 'x')",
    "join(fromJSON(env.DOC).objs.*.v)", "JOIN(fromJSON('[1,2]'), '-')",
    "toJSON(1.0)", "toJSON(1e21)", "toJSON(0.1)", "toJSON(-0.0)", "toJSON('a\"b\\\\c')", "toJSON('<>&')",
    "toJSON(fromJSON('{\"b\":1,\"a\":2}'))", "toJSON(fromJSON('{\"a\":{\"b\":[1,{\"c\":null}]}}'))", "toJSON(fromJSON('[]'))",
    "toJSON(fromJSON('{}'))", "toJSON(fromJSON('[[]]'))", "toJSON(fromJSON('[{}]'))", "toJSON(fromJSON('[{},[],null]'))",
    "toJSON(true)", "toJSON(null)", "toJSON(toJSON('a'))", "toJSON(fromJSON('1.10'))", "toJSON(fromJSON('1e2'))",
    "toJSON(fromJSON('0.30000000000000004'))", "toJSON(fromJSON('-1.5e-10'))", "toJSON(fromJSON('\"a\\/b\"'))",
    "toJSON(fromJSON('[1.0, 2.50]'))", "toJSON(fromJSON('{\"a\":0.1}').a)", "toJSON(fromJSON(env.DOC).fl)",
    "toJSON(fromJSON(env.DOC).obj)", "toJSON(fromJSON(env.DOC).arr)", "toJSON(fromJSON(env.DOC).nested)",
    "toJSON(fromJSON('\"\\t\\b\\f\\r\\n\"'))", "toJSON(fromJSON('\"\\u0000\"'))", "toJSON('''')", "toJSON('\\u')",
    "toJSON(1e-7)", "toJSON(123456789012345678)", "toJSON(2147483648)", "toJSON(fromJSON('1E+2'))",
    "toJSON(fromJSON('{\"a\":1,\"A\":2}'))", "toJSON(fromJSON('{\"A\":1,\"a\":2,\"b\":3}'))", "toJSON(fromJSON('[\"<\"]'))",
    "tojson(1)", "TOJSON(fromJSON('[1]'))", "toJson(null)",
    "fromJSON(' 1 ')", "fromJSON('\n[1]\n')", "fromJSON('{\"a\":1,\"a\":2}').a", "fromJSON('1E2')",
    "fromJSON('true')", "fromJSON('\"x\"')", "fromJSON('null')", "fromJSON('[1,]')", "fromJSON(1)", "fromJSON(true)",
    "fromJSON(1.5)", "fromJSON('1.0') == 1", "fromJSON('{\"A\":1,\"a\":2}').a", "fromJSON('{\"a\":{\"b\":1},\"a\":{\"c\":2}}').a",
    "fromJSON('\t{\"a\" : 1 }\r\n')", "fromJSON('\"\\u00e9\"') == 'É'", "FROMJSON('1')", "fromjson('[2]')[0]",
    "fromJSON(toJSON(fromJSON(env.DOC).obj)).key", "fromJSON(format('[{0}]', 5))[0]",
    "fromJSON(join(fromJSON('[1,2]'), ',')) == 1", "fromJSON(fromJSON('\"1\"'))", "fromJSON(fromJSON('\"[3]\"'))[0]",
    "hashFiles('nope-xd/**')", "hashFiles('**/nothing-xd')", "hashFiles('nope-xd', 'nope2-xd')", "hashFiles('NOPE-XD')",
    "hashFiles('.github/workflows/*.yml') != ''",
])
# string interpolation (no toJSON): value is 'v-' + text (an empty env value can vanish on Windows)
add('I', 'interp', [
    '1.5', '1e21', '-0.0', "fromJSON('1.0')", '0.1', "fromJSON('0.30000000000000004')", '1e-7', '123456789012345678',
    '2147483648', '0x7FFFFFFF', "fromJSON('1e300')", 'true', 'null', 'false', "fromJSON('[1]')", "fromJSON('{\"a\":1}')",
    "fromJSON(env.DOC).objs.*.name", '0.000001', '1e15', '1e16', '5e-324', "fromJSON('-1.5e-10')", "'a''b'",
    'fromJSON(env.DOC).f', '1.7976931348623157e308', "fromJSON('2.50')", "fromJSON('12345678901234567')",
])
# whole-expression env values (type kept, then converted to string)
add('W', 'whole', ['1.5', '1e21', "fromJSON('1.0')", 'true', 'false', '0', '0.1', "fromJSON('2.50')", "'x'"])

# step if: (status functions are allowed only here); the marker is printed when the step runs
add('G', 'if', [
    "success() == true", "success() == 1", "success() == 'true'", "always() && 'x'", "!cancelled()",
    "(success() || 'a') < 'b'", "format('{0}', success()) == 'true'", "toJSON(success()) == 'true'",
    "(always() && fromJSON('[]')) == fromJSON('[]')", "always() == always()", "success() && failure() == false",
    "'0'", "'false'", "0", "0.0", "-0.0", "''", "' '", "fromJSON('[]')", "fromJSON('{}')", "null", "'null'",
    "fromJSON(env.DOC).z", "fromJSON(env.DOC).arr", "env.EMPTY", "env.NOPE", "vars.NOPE", "inputs", "1.5",
    "'x' && 0", "0 || 'x'", "hashFiles('nope-xd/**')", "!hashFiles('nope-xd/**')", "success() && hashFiles('nope-xd/**') == ''",
    "always() && '${{' == '${{'", "${{ 1 == 1 }}", "${{ 0 }}", "${{ 'false' }}", "x${{ 0 }}", "${{ 0 }}${{ 0 }}",
    "${{ success() }} && false", "github.event_name == 'push' && success()", "GitHub.Event_Name == 'PUSH'",
])
# ---------------- run-time risky: one step each ----------------
add('R', 'risky', [
    "fromJSON('bad')", "fromJSON('{')", "fromJSON('')", "fromJSON(' ')", "fromJSON(null)", "fromJSON('tRue')",
    "format('{1}', 'a')", "format('{0}')", "format('{', 1)", "format('}', 1)", "format('{0:D}', 1)", "format('{0,5}', 1)",
    "format('{0 }', 1)", "format('{a}', 1)", "format('{{0}', 1)", "format('{0}}', 1)", "format('{-1}', 1)",
    "format('{2147483648}', 1)", "format('{0:}', 1)", "format('{0,}', 1)",
    f"({HF} || fromJSON('[]')) == fromJSON('[]')", f"({HF} || fromJSON('{{}}')) < fromJSON('{{}}')",
    f"({HF} || fromJSON('[]')) == 0", f"({HF} || fromJSON('[1]')) == 'Array'",
    "fromJSON(env.DOCBIG).big", "toJSON(fromJSON(env.DOCBIG))", "fromJSON(env.DOCBIG).big == 12345678901234567890",
    "format('{0}', fromJSON(env.DOCBIG).big)", "fromJSON(env.DOCBIG).p53 == 9007199254740992",
    "format('{0}', fromJSON(env.DOCBIG).i64)", "toJSON(fromJSON('12345678901234567890'))",
    "toJSON(fromJSON('9007199254740993'))", "toJSON(fromJSON('123456789012345678901234567890.5'))",
    "toJSON(fromJSON('1e309'))", "fromJSON('[1]')[0][0]", "toJSON(fromJSON('[1,2'))",
    "join(fromJSON('[1]'), fromJSON('[1]'))", "fromJSON('\"\\ud800\"') == 'x'", "contains(fromJSON('{}'), fromJSON('{}'))",
    "format('{0}', fromJSON('{\"a\":1,\"a\":2}'))",
])
# ---------------- load-time risky: one file each ----------------
add('X', 'load', [
    '0X1F', '1E3', 'Infinity', 'NaN', '-Infinity', 'TRUE', 'True', 'NULL', 'Null', 'FALSE', '1_000', '0x', '0b101',
    '- 1', '-(1)', '--1', '!!!1', '"a"', "'a' 'b'", '1 2', '(1', 'xyz.b', 'TOJSON(1)', 'Github.sha', 'GITHUB.event_name',
    "fromJSON('[1]').0", '.a', 'github..sha', "github.['sha']", 'github[sha]', "github['sha'", 'contains()',
    "contains('a')", "contains('a','b','c')", 'format()', 'join()', 'join(1,2,3)', 'toJSON()', 'toJSON(1,2)',
    'fromJSON()', "startsWith('a')", 'success(1)', 'unknownFn()', 'github.sha()', '(1)(2)', "'a'[0]", "('a').b",
    "('a')[0]", '1.a', 'true.x', 'null.x', 'null[0]', '!', '&&', '1 && && 2', '1 ||', '1 = 1', '1 === 1', '1 <> 2',
    '1 =< 2', 'github.*', 'github.*.x', 'env.*', 'github.*[0]', '1 == ', '== 1', '0x1F.5', '1e', '1e3.5', '01.5',
    '1..2', "'\\'", 'a-b', 'github.event_name-x', 'github.-a', 'github.a-', 'github._a', 'github.a_b', 'github.1a',
    "github['']", "github[1]", 'github[true]', 'github[null]', "format('{0}', 1,)", "format(,1)", 'toJSON(1 2)',
    "fromJSON('1') fromJSON('2')", '(((((((((((((((((((((((((((((((((((((((((((((((((((1)))))))))))))))))))))))))))))))))))))))))))))))))))',
    '!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(!(1))))))))))))))))))))))))))))))',
    "toJSON(1) == toJSON(1) == toJSON(1)", "hashFiles()", "hashFiles(1)", "hashFiles('a', 1)",
    'always(', 'cancelled() == cancelled()', 'failure(1)', 'success() || failure()', 'inputs.x.y.z',
    'job.steps', 'needs', 'needs.nope.result', 'steps.*.outcome', 'matrix.*', 'strategy.*',
])
add('Y', 'loadi', [  # templates (not wrapped in toJSON)
    "v-${{ '}}' }}", "v-${{ '${{' }}", "v-${{ '}}}' }}", "v-${{ format('}}{{') }}", "v-${{'a'}}", "v-${{1}}${{2}}",
    "v-${{ }}", "v-${{}}", "v-${{ 1 }", "v-${{ 1 }}}", "v-${{ '{' }}", "v-$${{ 1 }}", "v-${{ 1 }}x}}", "v-${{ 'a\n' }}",
    "v-${{\n1\n}}", "v-${{\t1\t}}", "v-${ { 1 }}", "v-${{ ${{ 1 }} }}", "v-${{ toJSON('}}') }}",
    "v-${{ fromJSON('{\"a\":\"}}\"}').a }}", "v-${{ 1 }}${{ '' }}${{ null }}", "v-${{ 'x' }}}}",
])

for _c, (_k, _e) in list(cases.items()):
    if _k in ('safe', 'hex') and '\n' in _e:
        cases[_c] = ('load', _e)
    if _k == 'if' and '${{' in _e:
        cases[_c] = ('loadif', _e)
cases['L005'] = ('load', cases['L005'][1])
SKIP = set()
sk = os.path.join(ROOT, 'findings', 'xd_skip.json')
if os.path.exists(sk):
    SKIP = set(json.load(open(sk)))


def printable(c):
    o = ord(c)
    return c in '\t\n\r' or 0x20 <= o <= 0x7e or 0xa0 <= o <= 0xd7ff or 0xe000 <= o <= 0xfffd or o >= 0x10000


def q(s):
    # YAML takes only printable characters raw; others become \uXXXX escapes
    out = json.dumps(s, ensure_ascii=False)
    return ''.join(c if printable(c) else '\\u%04x' % ord(c) for c in out)


def head(name, oses=('ubuntu-latest', 'windows-latest')):
    return [f'name: {name}', 'on: push', 'env:', f'  DOC: {q(DOC)}', f'  DOCBIG: {q(DOCBIG)}', '  DOC2: "two"', '  EMPTY: ""',
            'jobs:']


def job(lines, jid, oses=('ubuntu-latest', 'windows-latest')):
    lines += [f'  {jid}:', f'    name: {jid} (${{{{ matrix.os }}}})', '    strategy:', '      fail-fast: false',
              '      matrix:', f'        os: [{", ".join(oses)}]', '    runs-on: ${{ matrix.os }}', '    steps:',
              '      - id: o', '        shell: bash',
              '        run: printf "Val=1\\nLower=2\\n" >> "$GITHUB_OUTPUT"']


def env_entry(cid, kind, e):
    if kind == 'safe':
        return f'XD_{cid}', '${{ toJSON(' + e + ') }}'
    if kind == 'hex':
        return f'XH_{cid}', '${{ ' + e + ' }}'
    if kind == 'interp':
        return f'XD_{cid}', 'v-${{ ' + e + ' }}'
    if kind == 'whole':
        return f'XD_{cid}', '${{ ' + e + ' }}'
    if kind == 'risky':
        return f'XD_{cid}', '${{ toJSON(' + e + ') }}'
    if kind == 'load':
        return f'XD_{cid}', '${{ toJSON(' + e + ') }}'
    if kind == 'loadi':
        return f'XD_{cid}', e


def step(lines, entries, name, risky=False):
    lines += [f'      - name: {name}', '        if: always()', '        shell: bash']
    if risky:
        lines += ['        continue-on-error: true']
    lines += ['        env:'] + [f'          {k}: {q(v)}' for k, v in entries]
    lines += ['        run: |'] + ['          ' + ln for ln in PRINT.splitlines()]


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def main(rnd_no):
    fz = os.path.join(ROOT, 'fixtures', f'xd-fuzz{rnd_no}')
    ld = os.path.join(ROOT, 'fixtures', f'xd-load{rnd_no}')
    for d in (fz, ld):
        shutil.rmtree(d, ignore_errors=True)
    groups = {'lit': 'LH', 'cmp': 'C', 'ord': 'OK', 'logic': 'B', 'prop': 'P', 'fn': 'F', 'interp': 'IW'}
    n = 0
    for fname, prefixes in groups.items():
        sel = [(c, k, e) for c, (k, e) in cases.items() if c[0] in prefixes and k in ('safe', 'hex', 'interp', 'whole') and c not in SKIP]
        lines = head(fname)
        job(lines, fname)
        for i in range(0, len(sel), 12):
            chunk = sel[i:i + 12]
            step(lines, [env_entry(c, k, e) for c, k, e in chunk], f'{chunk[0][0]}-{chunk[-1][0]}')
        write(os.path.join(fz, '.github', 'workflows', fname + '.yml'), lines)
        n += len(sel)
    sel = [(c, k, e) for c, (k, e) in cases.items() if k == 'if' and c not in SKIP]
    lines = head('ifs')
    job(lines, 'ifs')
    for c, k, e in sel:
        lines += [f'      - name: {c}', f'        if: {q(e)}', '        shell: bash', f'        run: echo "DIFF::{c}=ran"']
    write(os.path.join(fz, '.github', 'workflows', 'ifs.yml'), lines)
    n += len(sel)
    sel = [(c, k, e) for c, (k, e) in cases.items() if k == 'risky' and c not in SKIP]
    lines = head('risky')
    job(lines, 'risky')
    for c, k, e in sel:
        step(lines, [env_entry(c, k, e)], c, risky=True)
    lines += ['      - name: after', '        if: always()', '        shell: bash', '        run: echo "DIFF::after=ok"']
    write(os.path.join(fz, '.github', 'workflows', 'risky.yml'), lines)
    n += len(sel)
    sel = [(c, k, e) for c, (k, e) in cases.items() if k in ('load', 'loadi', 'loadif') and c not in SKIP]
    for c, k, e in sel:
        lines = head(c)
        job(lines, 'j', oses=('ubuntu-latest',))
        if k == 'loadif':
            lines += ['      - name: p', f'        if: {q(e)}', '        shell: bash', f'        run: echo "DIFF::{c}=ran"']
        else:
            step(lines, [env_entry(c, k, e)], 'p')
        write(os.path.join(ld, '.github', 'workflows', c + '.yml'), lines)
    with open(os.path.join(ROOT, 'findings', 'xd_cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print('run cases', n, 'load files', len(sel))


if __name__ == '__main__':
    main(sys.argv[1])
