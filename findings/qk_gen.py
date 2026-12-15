#!/usr/bin/env python3
"""QK generator: expression fuzz tables, one DIFF::<id>=<value> marker per case.

Fixtures:
  qk-num   number to string: values x sources (literal, fromJSON scalar, array item, object property,
           matrix item) x sinks (raw, format, toJSON, contains, case, compare to own text) and array sinks
           (toJSON of array/object, join with 1/2 items, number separator, filters). Sites: step env:
           (many per step), run: text, step if:.
  qk-mix   string to number coercion, case(), object filters, property access on scalars (step env:,
           small groups; risky cases one per step).
  qk-ld    cases that can refuse the file at load: one workflow file per case (ubuntu only).
Usage: python findings/qk_gen.py [num|mix|ld]...
"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# number texts: JSON and expression literal at the same time
NUMS = [
    '5e-324', '2.2250738585072014e-308', '1.7976931348623157e308', '1e21', '1e-7', '1e-5', '0.0001', '0.00001234',
    '123456789012345.6', '999999999999999.9', '99999999999999.99', '0.30000000000000004', '9007199254740993',
    '-1e-7', '1e15', '1e14', '0.1', '1.5', '4.35', '1e20', '123456789.123456789', '2.5e-5', '1e+21', '1E21',
    '12345678901234567890', '-12345678901234.56', '7e22', '1.0000000000000002', '0.9999999999999999',
    '2147483648', '-2147483649', '4294967296.5',
    # exact binary values with a 16th significant digit 5 (G15 tie)
    '100000000000000.5', '123456789012344.5', '10000000000000.25', '1000000000000.125', '-100000000000000.5',
    '100000000000002.5', '0.000030517578125', '1.52587890625e-5', '9.5367431640625e-7', '3.0517578125e-5',
    '1125899906842624.5', '4503599627370495.5', '999999999999999.5', '0.1000000000000000055511151231257827',
]

SRC = {
    'L': lambda v: v,
    'J': lambda v: "fromJSON('%s')" % v,
    'A': lambda v: "fromJSON('[%s]')[0]" % v,
    'O': lambda v: "fromJSON('{\"k\":%s}').k" % v,
}
SINK = {
    'raw': lambda x: x,
    'fmt': lambda x: "format('<{0}>', %s)" % x,
    'tj': lambda x: 'toJSON(%s)' % x,
    'ctE': lambda x: "contains(%s, 'E')" % x,
    'cs': lambda x: 'case(true, %s, 0)' % x,
    'eqs': lambda x: "format('{0}', %s) == %s" % (x, x),
}
ARR = {
    'tja': lambda v: "toJSON(fromJSON('[%s]'))" % v,
    'tjo': lambda v: "toJSON(fromJSON('{\"k\":%s}'))" % v,
    'tjoa': lambda v: "toJSON(fromJSON('[{\"k\":%s}]'))" % v,
    'tjf': lambda v: "toJSON(fromJSON('[{\"k\":%s}]').*.k)" % v,
    'j1': lambda v: "join(fromJSON('[%s]'))" % v,
    'j1s': lambda v: "join(fromJSON('[%s]'), '-')" % v,
    'j2': lambda v: "join(fromJSON('[%s,%s]'), '-')" % (v, v),
    'jf': lambda v: "join(fromJSON('[{\"k\":%s},{\"k\":1}]').*.k, '-')" % v,
    'jsep': lambda v: "join(fromJSON('[\"a\",\"b\"]'), %s)" % v,
    'ca': lambda v: "contains(fromJSON('[%s]'), %s)" % (v, v),
    'cat': lambda v: "contains(fromJSON('[%s]'), '%s')" % (v, v),
    'eqt': lambda v: "'%s' == %s" % (v, v),
    'ltt': lambda v: "'%s' < %s" % (v, v),
    'fi': lambda v: "format('{0}', (fromJSON('[{\"k\":%s}]').*.k)[0])" % v,
    'tjc': lambda v: "toJSON(case(true, fromJSON('[%s]'), 0))" % v,
    'tjm': lambda v: None,  # matrix, filled per index
}

STEP_RUN = r'''for n in %s; do v="${!n}"; v="${v//$'\r'/\\r}"; v="${v//$'\n'/\\n}"; printf 'DIFF::%%s=%%s\n' "$n" "$v"; done'''


def q(s):
    return json.dumps(s, ensure_ascii=False)


def env_steps(cases, per, prefix):
    """cases: list of (id, expr). Steps with env: blocks, per cases per step."""
    out = []
    for i in range(0, len(cases), per):
        chunk = cases[i:i + per]
        lines = ['      - name: %s%03d' % (prefix, i // per), '        if: always()', '        continue-on-error: true',
                 '        shell: bash', '        env:']
        for cid, e in chunk:
            lines.append('          %s: %s' % (cid, q('${{ %s }}' % e)))
        lines.append('        run: ' + q(STEP_RUN % ' '.join(c for c, _ in chunk)))
        out.append('\n'.join(lines))
    return out


def head(name, matrix_extra='', runs='${{ matrix.os }}', jobname=None):
    return '''name: %s
on: push
jobs:
  %s:
    name: %s
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]%s
    runs-on: %s
    timeout-minutes: 5
    steps:
''' % (name, name, jobname or (name + '-${{ matrix.os }}'), matrix_extra, runs)


def write(fx, files, readme, cases):
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for fn, text in files.items():
        with open(os.path.join(d, '.github', 'workflows', fn), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8') as f:
        f.write(readme)
    with open(os.path.join(d, 'cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, indent=0, ensure_ascii=False)
    with open(os.path.join(d, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    tot = sum(os.path.getsize(os.path.join(dp, x)) for dp, _, fs in os.walk(d) for x in fs)
    print(fx, 'files', len(files), 'bytes', tot, 'cases', len(cases))


def gen_num():
    cases = {}
    scal, arr = [], []
    for vi, v in enumerate(NUMS):
        for sk, sf in SRC.items():
            for kk, kf in SINK.items():
                cid = 'N%02d%s_%s' % (vi, sk, kk)
                e = kf(sf(v))
                scal.append((cid, e))
                cases[cid] = e
        for ak, af in ARR.items():
            if ak == 'tjm':
                e = 'toJSON(matrix.nums[%d])' % vi
                arr.append(('N%02dM_tj' % vi, e))
                cases['N%02dM_tj' % vi] = e
                e = 'matrix.nums[%d]' % vi
                arr.append(('N%02dM_raw' % vi, e))
                cases['N%02dM_raw' % vi] = e
                continue
            cid = 'N%02dX_%s' % (vi, ak)
            e = af(v)
            arr.append((cid, e))
            cases[cid] = e
    mx = '\n        nums: [[%s]]' % ', '.join(NUMS)
    # env site: 2 workflows
    w1 = head('qk-n1', mx, jobname='n1-${{ matrix.os }}') + '\n'.join(env_steps(scal, 90, 's')) + '\n'
    w2 = head('qk-n2', mx, jobname='n2-${{ matrix.os }}') + '\n'.join(env_steps(arr, 90, 'a')) + '\n'
    # run: text site and if: site
    rl, il = [], []
    for vi, v in enumerate(NUMS):
        for sk in ('L', 'J', 'O'):
            x = SRC[sk](v)
            rl.append('echo "DIFF::R%02d%s=a${{ %s }}b"' % (vi, sk, x))
            cases['R%02d%s' % (vi, sk)] = 'a${{ %s }}b' % x
        conds = {
            'fe': "format('{0}', %s) == toJSON(%s)" % (v, v),
            'jt': "toJSON(fromJSON('[%s]')) == format('[{1}  {0}{1}]', %s, fromJSON('\"\\n\"'))" % (v, v),
            'st': "'%s' == fromJSON('%s')" % (v, v),
        }
        for ck, c in conds.items():
            cid = 'I%02d%s' % (vi, ck)
            il.append('      - name: %s\n        if: %s\n        run: echo "DIFF::%s=ran"' % (cid, q('${{ %s }}' % c), cid))
            cases[cid] = 'if: ' + c
    w3 = head('qk-n3', jobname='n3-${{ matrix.os }}') + '      - name: run-text\n        shell: bash\n        run: |\n' + \
        '\n'.join('          ' + x for x in rl) + '\n' + '\n'.join(il) + '\n'
    write('qk-num', {'n1.yml': w1, 'n2.yml': w2, 'n3.yml': w3},
          '# qk-num\nNumber to string fuzz. Generated by findings/qk_gen.py num.\n', cases)


COERCE = [
    "'1E+21' == 1e21", "'1e21' == 1e21", "' 1e21 ' == 1e21", "'1e-7' == 1e-7", "'1E-07' == 1e-7",
    "'0.3' == 0.30000000000000004", "'5e-324' == 5e-324", "'4.94065645841247E-324' == 5e-324", "'2e-324' == 0",
    "'1e309' == fromJSON('\"Infinity\"')", "'-1e309' < -1e308", "'9007199254740993' == 9007199254740992",
    "'0x1F' < 32", "'0x1F' > 30", "'0x' == 0", "'' < 1", "'' > -1", "' ' == 0", "'-' < 1", "'\t' == 0",
    "'1e3' < '2'", "'1e3' < 2", "'Infinity' > 1e308", "'-Infinity' < -1e308", "'+0' == 0", "'00' == 0",
    "'0.0e0' == 0", "'1.' < 2", "'.5' < 1", "'5.' == 5", "'+5' == 5", "'1_000' == 1000", "'1,000' == 1000",
    "'0b11' == 3", "'0O17' == 15", "'017' == 17", "'0x10' == '16'", "true < '2'", "true == '1.0'",
    "false == ' '", "null == 0", "null < 1", "null > -1", "0x1F == '31'", "1e21 == '1000000000000000000000'",
    "1e21 < '1e22'", "fromJSON('\"1e21\"') == 1e21", "fromJSON('\"0x10\"') == 16", "'0x10' == 0x10",
    "'0x7FFFFFFF' == 2147483647", "'0x80000000' == 2147483648", "'0xFFFFFFFFF' == 68719476735",
    "'0x1p4' == 16", "'1e+3' == 1000", "'+.5' == 0.5", "'-.5' == -0.5", "'1e1000' > 1", "'0e5' == 0",
    "'1e-400' == 0", "'-0.0' == 0", "' +1 ' == 1", "'1 ' < '1  '", "'10' > 9", "'10' > '9'",
    "'0x10' > '0x9'", "'1e2' > '1e10'", "'abc' == 0", "'abc' < 1", "'abc' >= 0",
    "'12abc' == 12", "'1 2' == 12", "'\u0661' == 1", "'١٢' == 12", "'1e21' == '1E+21'",
    "format('{0}', 1e21) == '1e21'", "format('{0}', 1e21) == 1e21", "toJSON(1e21) == 1e21",
    "join(fromJSON('[1e21]')) == 1e21", "'0.1' == 0.1", "'.1e1' == 1", "'1e-7' < 1e-6",
    "fromJSON('\"0x1F\"') < 32", "fromJSON('\" 31 \"') == 31", "fromJSON('\"\"') == 0", "fromJSON('\"-\"') == 0",
    "fromJSON('[]') == 0", "1 == fromJSON('true')", "2 > fromJSON('true')", "'true' == true", "'True' == true",
]

FILTERS = [
    "toJSON(fromJSON('[[1,2],[3]]').*)", "toJSON(fromJSON('[[1,2],[3]]').*.*)",
    "toJSON(fromJSON('[[{\"a\":1}],[{\"a\":2}]]').*.a)", "toJSON(fromJSON('[[{\"a\":1}],[{\"a\":2}]]').*.*.a)",
    "toJSON(fromJSON('{\"x\":{\"a\":1}}').*.a)", "toJSON(fromJSON('{\"x\":{\"a\":1},\"y\":{\"b\":2}}').*.a)",
    "toJSON(fromJSON('{\"x\":[1,2]}').*.*)", "toJSON(fromJSON('null').*)", "toJSON(fromJSON('\"abc\"').*)",
    "toJSON(fromJSON('1').*)", "toJSON(fromJSON('true').*)", "toJSON(fromJSON('[]').*)", "toJSON(fromJSON('{}').*)",
    "toJSON(fromJSON('[1,2]').*[0])", "toJSON(fromJSON('[[1,2],[3,4]]').*[0])",
    "toJSON(fromJSON('[{\"a\":[1,2]},{\"a\":[3]}]').*.a[0])", "toJSON(fromJSON('[{\"a\":[1,2]},{\"a\":[3]}]').*.a.*)",
    "toJSON(fromJSON('[{\"a\":[1,2]},{\"a\":[3]}]').*.a[1])", "toJSON(fromJSON('[{\"a\":1}]').*['a'])",
    "toJSON(fromJSON('[{\"a\":{\"b\":1}},{\"a\":{\"b\":2}}]').*.a.b)", "toJSON(fromJSON('[{\"A\":1}]').*.a)",
    "toJSON(fromJSON('[{\"a\":null},{\"b\":1}]').*.a)", "toJSON(fromJSON('[{\"a\":1},null,2,\"s\",[3]]').*.a)",
    "toJSON(fromJSON('[1,2]').*.a)", "toJSON(fromJSON('[{\"a\":1}]').*.a.b)", "toJSON(fromJSON('[{\"a\":[[1],[2]]}]').*.a.*.*)",
    "toJSON(fromJSON('[{\"a\":1}]').*.*)", "toJSON(fromJSON('{\"x\":{\"y\":{\"z\":1}}}').*.*.*)",
    "toJSON(fromJSON('[{\"a\":1},{\"a\":2}]').*.a[0])", "toJSON((fromJSON('[{\"a\":1},{\"a\":2}]').*.a)[1])",
    "join(fromJSON('[{\"a\":1},{\"a\":2}]').*.a, '-')", "join(fromJSON('[[1,2],[3]]').*, '-')",
    "join(fromJSON('[[1,2],[3]]').*.*, '-')", "format('{0}', fromJSON('[{\"a\":1}]').*.a)",
    "contains(fromJSON('[{\"a\":1},{\"a\":2}]').*.a, 2)", "contains(fromJSON('[{\"a\":1},{\"a\":2}]').*.a, '2')",
    "contains(fromJSON('[{\"a\":\"x\"}]').*.a, 'X')", "contains(fromJSON('[[1,2]]').*, 1)",
    "contains(fromJSON('[[1,2]]').*.*, 1)", "contains(fromJSON('{\"x\":{\"a\":1}}').*.a, 1)",
    "contains(fromJSON('[{\"a\":1e21}]').*.a, '1E+21')", "contains(fromJSON('[{\"a\":null}]').*.a, null)",
    "contains(fromJSON('[{\"b\":1}]').*.a, null)", "toJSON(fromJSON('[{\"a\":1}]').*.a == fromJSON('[1]'))",
    "toJSON(!fromJSON('[]').*)", "toJSON(fromJSON('null').* && 'y')", "toJSON(fromJSON('{\"b\":1,\"a\":2}').*)",
    "toJSON(fromJSON('[{\"b\":1,\"a\":2}]').*.*)", "toJSON(fromJSON('{\"x\":{\"b\":1,\"a\":2}}').x.*)",
    "toJSON(fromJSON('[{\"a\":1}]').*.a.length)", "toJSON(fromJSON('[\"abc\"]').*.length)",
    "toJSON(fromJSON('[{\"a\":1}]').*.a.*)", "toJSON(fromJSON('[{\"a\":{\"b\":[1,2]}}]').*.a.b[1])",
    "toJSON(fromJSON('[{\"a\":1}]').*[0])", "toJSON(fromJSON('[{\"a\":1}]').*['A'])",
    "toJSON(fromJSON('[{\"a\":1}]').*[format('{0}', 'a')])", "toJSON(fromJSON('[[1,2]]').*[1.5])",
    "toJSON(fromJSON('[[1,2]]').*['1'])", "toJSON(fromJSON('[[1,2]]').*[-1])", "toJSON(fromJSON('[[1,2]]').*[true])",
    "toJSON(fromJSON('[{\"1\":\"x\"}]').*[1])", "toJSON(fromJSON('[1,[2,[3]]]').*.*.*)",
    "toJSON(fromJSON('[{\"a\":1},{\"a\":2}]').*.a.*)", "toJSON(case(true, fromJSON('[{\"a\":1}]'), null).*.a)",
    "toJSON((true && fromJSON('[{\"a\":1}]')).*.a)", "toJSON(fromJSON(toJSON(fromJSON('[{\"a\":1}]').*.a)))",
    "toJSON(fromJSON('[{\"a\":\"1e21\"}]').*.a)", "toJSON(fromJSON('[{\"a\":1e21},{\"a\":5e-324}]').*.a)",
    "toJSON(fromJSON('{\"x\":{\"a\":1e21}}').*.a)", "toJSON(fromJSON('{\"x\":[{\"a\":1}]}').x.*.a)",
    "toJSON(fromJSON('{\"x\":[{\"a\":1}]}')['x'].*.a)", "toJSON(fromJSON('[{\"a\":1}]')[0].*)",
    "format('{0}', (fromJSON('[{\"a\":1e21}]').*.a)[0])", "join((fromJSON('[[1,2],[3]]').*)[0], '+')",
    "toJSON(fromJSON('[{\"a\":[]},{\"a\":[1]}]').*.a.*)", "toJSON(fromJSON('[{\"a\":{}},{\"a\":{\"b\":1}}]').*.a.*)",
    "toJSON(fromJSON('[{\"a\":{\"x\":1}},{\"a\":[2]}]').*.a.*)", "toJSON(fromJSON('{\"a\":1}').*)",
    "toJSON(fromJSON('{\"a\":[1]}').a.*)", "toJSON(fromJSON('[[[1]]]').*[0][0])", "toJSON(fromJSON('[[[1]]]').*.*[0])",
    "toJSON(fromJSON('[{\"a\":[{\"b\":1}]}]').*.a.*.b)", "toJSON(fromJSON('[{\"a\":[{\"b\":1}]}]').*.a[0].b)",
    "toJSON(fromJSON('[{\"a\":1}]').*.a[0].b)", "toJSON(length(fromJSON('[1]')) || 'x')" if False else "toJSON(fromJSON('[0,false,null,\"\"]').*)",
    "toJSON(fromJSON('[{\"a\":0},{\"a\":false},{\"a\":\"\"}]').*.a)", "toJSON(fromJSON('{\"a\":null}').*)",
    "toJSON(fromJSON('[{\"a\":1}]').*.a[1.5])", "toJSON((fromJSON('[{\"a\":1}]').*)[0].a)",
    "toJSON(((fromJSON('[{\"a\":[5]}]').*.a)[0])[0])", "toJSON(fromJSON('[{\"a\":1}]').*.a || 'x')",
    "toJSON(fromJSON('[]').* || 'x')", "toJSON(fromJSON('null').*.a || 'x')",
]

PROPS = [
    "toJSON(fromJSON('1').a)", "toJSON(fromJSON('true')['x'])", "toJSON(fromJSON('\"abc\"').length)",
    "toJSON(fromJSON('\"abc\"')[0])", "toJSON(fromJSON('[1,2]').length)", "toJSON(fromJSON('1')[0])",
    "toJSON(fromJSON('null').a)", "toJSON(fromJSON('null').a.b)", "toJSON(fromJSON('1.5').a)",
    "toJSON(fromJSON('{\"a\":1}').a.b)", "toJSON(fromJSON('{\"a\":true}').a.x)", "toJSON(fromJSON('{\"a\":\"s\"}').a[0])",
    "toJSON(format('{0}', 'x').a)", "toJSON(strategy.job-index.x)", "toJSON(strategy['job-index'][0])",
    "toJSON(job.status.x)", "toJSON(fromJSON('[{\"a\":1}]')[0].a.b)", "toJSON(fromJSON('{\"a\":1}')['a']['b'])",
    "toJSON(env.QK_NOPE.x)", "toJSON(runner.os.length)", "toJSON(fromJSON('{\"length\":5}').length)",
    "toJSON(true && fromJSON('1').a)", "toJSON(fromJSON('1e21').a)", "toJSON(fromJSON('\"abc\"')['length'])",
    "toJSON(fromJSON('[1]')['0'])", "toJSON(fromJSON('[1]')[' 0'])", "toJSON(fromJSON('{\"0\":1}')[0])",
    "toJSON(fromJSON('{\"1e21\":1}')[1e21])", "toJSON(fromJSON('{\"1E+21\":1}')[1e21])",
    "toJSON(fromJSON('{\"0.1\":1}')[0.1])", "toJSON(fromJSON('{\"1\":1}')[1.0])", "toJSON(fromJSON('{\"true\":1}')[true])",
    "toJSON(fromJSON('{\"True\":1}')[true])", "toJSON(fromJSON('{\"null\":1}')[null])", "toJSON(fromJSON('{\"\":1}')[null])",
    "toJSON(fromJSON('{\"-0\":1}')[fromJSON('-0')])", "toJSON(fromJSON('{\"5E-324\":1}')[5e-324])",
    "toJSON(fromJSON('{\"4.94065645841247E-324\":1}')[5e-324])", "toJSON(fromJSON('[10,20,30]')[1e0])",
    "toJSON(fromJSON('[10,20,30]')[2.9999999999999999])", "toJSON(fromJSON('[10,20,30]')[1.9999999])",
    "toJSON(fromJSON('[10,20,30]')['1.5'])", "toJSON(fromJSON('[10,20,30]')['0x1'])", "toJSON(fromJSON('[10,20,30]')[' 1 '])",
    "toJSON(fromJSON('[10,20,30]')['1e0'])", "toJSON(fromJSON('[10,20,30]')[true])", "toJSON(fromJSON('[10,20,30]')[null])",
    "toJSON(fromJSON('[10,20,30]')[fromJSON('[1]')])", "toJSON(fromJSON('[10,20,30]')[5e-324])",
    "toJSON(fromJSON('[10,20,30]')[1e21])", "toJSON(fromJSON('[10,20,30]')[-0.5])", "toJSON(fromJSON('[10,20,30]')['-0'])",
]

CASES = [
    "toJSON(case(true, 1e21, 0))", "case(false, 0, 1e21)", "case(true, 5e-324, 0)", "toJSON(case(1 == 1, fromJSON('[1e21]'), 0))",
    "case(case(true, false, true), 'x', 'y')", "case(true, case(false, 'a', 'b'), 'c')", "case(false, 'a', case(true, 'b', 'c'))",
    "case(!0, 'a', 'b')", "case(fromJSON('true'), 'a', 'b')", "case(contains('abc', 'B'), 'a', 'b')",
    "case(false, 'a', false, 'b', 'c')", "case(false, 'a', false, 'b', false, 'c', 'd')",
    "fromJSON('[10,20]')[case(true, 1, 0)]", "case(true, 'a', 'b') == 'A'", "toJSON(case(true, null, 1))",
    "toJSON(case(false, 1, null))", "format('{0}{1}', case(true, 1, 2), case(false, 1, 2))",
    "join(case(true, fromJSON('[1,2]'), 0), case(true, '+', '-'))", "contains(case(true, fromJSON('[1,2]'), 0), 2)",
    "toJSON(case(true, fromJSON('{\"a\":1}'), 0).a)", "toJSON(case(true, 'x', 'y')[0])", "toJSON(!case(true, 0, 1))",
    "case(true && true, 'a', 'b')", "case(true || fromJSON('x'), 'a', 'b')", "case(1 < 2, 'lt', 'ge')",
    "case('a' == 'A', 'eq', 'ne')", "case(null == null, 'a', 'b')", "toJSON(case(false, 1, false, 2, fromJSON('[3]')))",
    "case(true, fromJSON('1e21'), 0)", "toJSON(case(true, 0x1F, 0))", "case(true, '', 'x') || 'empty'",
    "toJSON(case(true, fromJSON('[]'), 1) && 'y')", "format('{0}', case(true, fromJSON('[1]'), 1))",
    "Case(true, 'a', 'b')", "case(github.event_name == 'push', 'p', 'o')", "case(true, github.event_name, 'x')",
    "case(false, github.nope.x, env.QK_E)", "toJSON(case(true, fromJSON('{\"b\":1}'), 0))",
    "case(true, 'a,b', 'c')", "case(true, 'a)b', 'c')", "case(true, format('{0},{1}', 1, 2), 'c')",
    "case(fromJSON('[1,2]')[0] == 1, 'one', 'no')", "case(true, fromJSON('[1,2]'), 0)[1]",
    "toJSON(case(false, 1, true, fromJSON('{\"a\":[1e21]}'), 3).a)", "case(true, 1.0, 2)", "case(true, 0.1, 2)",
    "toJSON(case(true, 0.30000000000000004, 0))", "case(1 == 1, 'a', fromJSON('x'))", "case(false, fromJSON('x'), 'b')",
    "toJSON(case(true, case(true, case(true, 1e-7, 0), 0), 0))", "case(true, 'x', 'y') == case(false, 'y', 'X')",
    "toJSON(contains(fromJSON('[\"a\"]'), case(true, 'A', 'b')))", "startsWith(case(true, 'abc', 'x'), 'AB')",
    "case(startsWith('abc', 'A'), 'y', 'n')", "case(endsWith('abc', 'C'), 'y', 'n')", "case(!!'', 'a', 'b')",
    "case(fromJSON('[1]') == fromJSON('[1]'), 'same', 'diff')", "case(1 == '1', 'a', 'b')", "case('' == 0, 'a', 'b')",
]

# risky: one per step
RISKY = [
    "case('true', 'a', 'b')", "case(fromJSON('[]'), 'a', 'b')", "case(env.QK_T, 'a', 'b')", "case(1 == 1 && 'x', 'a', 'b')",
    "case(false, 'a', 'x' || true, 'b', 'c')", "case(steps.nope.outcome == null, 'a', 'b')", "case(fromJSON('1'), 'a', 'b')",
    "case(null || false, 'a', 'b')", "case(false, 'a', null, 'b', 'c')", "case(true, 'a', null, 'b', 'c')",
    "case(fromJSON('null'), 'a', 'b')", "case(fromJSON('\"true\"'), 'a', 'b')", "case(!null, 'a', 'b')",
    "case(true, 'a', 1, 'b', 'c')", "case(false, 'a', 1, 'b', 'c')", "toJSON(fromJSON('\"abc\"').*.*)",
    "format('{0}', fromJSON('[{\"a\":1}]').*.a[0].b)", "fromJSON('[1]').*", "fromJSON('{\"a\":1}').*",
    "fromJSON('[{\"a\":1}]').*.a", "fromJSON('1').a", "fromJSON('[1]')", "case(true, fromJSON('[1]'), 0)",
    "case(true, fromJSON('{\"a\":1}'), 0)", "case(false, 0, fromJSON('[]'))", "join(fromJSON('[{\"a\":1}]').*.a)",
]


def gen_mix():
    cases = {}
    groups = [('C', COERCE, 'toJSON(%s)'), ('F', FILTERS, '%s'), ('P', PROPS, '%s'), ('K', CASES, 'toJSON(%s)')]
    steps = []
    for p, lst, wrap in groups:
        cs = []
        for i, e in enumerate(lst):
            cid = '%s%03d' % (p, i)
            ee = wrap % e
            cs.append((cid, ee))
            cases[cid] = ee
        steps += env_steps(cs, 10, p.lower())
    rs = []
    for i, e in enumerate(RISKY):
        cid = 'X%03d' % i
        cases[cid] = e
        rs.append('''      - name: x%03d
        id: x%03d
        if: always()
        continue-on-error: true
        shell: bash
        env:
          QK_V: %s
        run: printf 'DIFF::%s=%%s\\n' "${QK_V//$'\\n'/\\\\n}"
      - name: x%03do
        if: always()
        shell: bash
        run: echo "DIFF::%so=${{ steps.x%03d.outcome }}"''' % (i, i, q('${{ %s }}' % e), cid, i, cid, i))
    envblock = '    env:\n      QK_T: "true"\n      QK_E: "e-val"\n'
    w1 = head('qk-m1', jobname='m1-${{ matrix.os }}').replace('    steps:\n', envblock + '    steps:\n') + '\n'.join(steps) + '\n'
    w2 = head('qk-m2', jobname='m2-${{ matrix.os }}').replace('    steps:\n', envblock + '    steps:\n') + '\n'.join(rs) + '\n'
    write('qk-mix', {'m1.yml': w1, 'm2.yml': w2}, '# qk-mix\nCoercion, filters, property access, case(). findings/qk_gen.py mix.\n', cases)


LOAD = [
    "case(true, 'a')", "case(true, 'a', false, 'b')", "false && case(true, 'a', false, 'b')", "true['x']", "true.x",
    "(1).a", "null['a']", "'abc'.*", "1_000", "0b1", "0B1", "0O17", "+.5e1", "1e1_0", ".5e-3", "5.e-3", "(true)['x']",
    "(null).a", "toJSON(true.*)", "case(1, 'a', 'b')", "case('x', 'a', 'b')", "case(null, 'a', 'b')",
    "false && case(1, 'a', 'b')", "true || case(true, 'a')", "case(true, 'a', 'b',)", "1e21.x", "(1e21).x",
    "fromJSON('1').*.*", "'a'[0]", "(0x1F).a", "case(true, 'a', 'b') .x", "case(0x1, 'a', 'b')",
    "case(1 == 1, 'a', 'b', 'c', 'd')", "false && case()", "case(case(true, 'a'), 'b', 'c')",
    "1e05", "1e-05", "1E+05", "1.5e-07", "1e00", "-1e-05", "toJSON(1e-05)", "1e+00", "1e-0", "fromJSON('1e-05')",
]
IFS = ["1e-05 > 0", "1E05 == 100000", "format('{0}', 2.5e-07) != ''"]


def gen_ld():
    files, cases = {}, {}
    for i, e in enumerate(LOAD):
        cid = 'L%03d' % i
        cases[cid] = e
        files['ld-%03d.yml' % i] = '''name: qk-ld-%03d
on: push
jobs:
  ld%03d:
    runs-on: ubuntu-latest
    timeout-minutes: 2
    steps:
      - name: v
        continue-on-error: true
        shell: bash
        env:
          QK_V: %s
        run: printf 'DIFF::%s=%%s\\n' "$QK_V"
      - run: echo "DIFF::%sok=loaded"
''' % (i, i, q('${{ %s }}' % e), cid, cid)
    for i, c in enumerate(IFS):
        cid = 'LI%02d' % i
        cases[cid] = 'if: ' + c
        files['ldif-%02d.yml' % i] = '''name: qk-ldif-%02d
on: push
jobs:
  ldif%02d:
    runs-on: ubuntu-latest
    timeout-minutes: 2
    steps:
      - if: %s
        run: echo "DIFF::%s=ran"
      - run: echo "DIFF::%sok=loaded"
''' % (i, i, c, cid, cid)
    write('qk-ld', files, '# qk-ld\nOne file per load-time case. findings/qk_gen.py ld.\n', cases)


if __name__ == '__main__':
    for a in sys.argv[1:] or ['num', 'mix', 'ld']:
        {'num': gen_num, 'mix': gen_mix, 'ld': gen_ld}[a]()
