"""YW generator: expression coercion / functions / sites fixtures.

python findings/yw_gen.py  -> writes fixtures/yw-expr1, fixtures/yw-sites1 and findings/yw_cases.json
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cases = {}  # id -> (group, kind, expr)


def add(prefix, group, kind, exprs):
    n = sum(1 for k in cases if k.startswith(prefix) and k[len(prefix):].isdigit())
    for i, e in enumerate(exprs):
        cid = f'{prefix}{n + i:03d}'
        assert cid not in cases, cid
        cases[cid] = (group, kind, e)


def p(x):
    return f'({x})'


# ---------- raw interpolation (no toJSON) ----------
RAW_NUM = ['1', '1.0', '1.5', '0.1', '100', '1e3', '1E3', '1e15', '1e16', '1e17', '1e20', '1e21', '1e22', '1e-4',
           '1e-5', '1e-6', '1e-7', '0.000001', '0.0000001', '123456789012345678', '12345678901234567890',
           '1.23456789012345678', '3.14159265358979', '3.141592653589793', '2147483648', '-2147483649',
           '1e14', '99999999999999999', '0.5', '-1.5', '9007199254740993', '4.35', '0.30000000000000004',
           '100.0', '1.10', '2.50', '1234567.0', '0.1e1', '12e-1',
           "fromJSON('0.30000000000000004')", "fromJSON('0.3333333333333333')", "fromJSON('2.5e-5')",
           "fromJSON('1e21')", "fromJSON('1e20')", "fromJSON('1E3')", "fromJSON('1.0')", "fromJSON('-1.5')",
           "fromJSON('9007199254740993')", "fromJSON('4.35')", "fromJSON('1.7976931348623157e308')",
           "fromJSON('5e-324')", "fromJSON('123456789.123456789')", "fromJSON('0.1')", "fromJSON('1e-7')",
           "fromJSON('100000000000000000000')", "fromJSON('1234567890123456789')", "fromJSON('0.000001')",
           "fromJSON('1.5e300')", "fromJSON('2e-310')", "fromJSON('12345678.9')", "fromJSON('1e15')",
           "fromJSON('1e16')", "fromJSON('123456789012345')", "fromJSON('1234567890123456')",
           "fromJSON('0.1234567890123456789')", "fromJSON('-0.0001')", "fromJSON('1e-5')",
           "fromJSON('[1.5]')[0]", "fromJSON('{\"a\":2.0}').a", "strategy.job-index", "strategy.job-total"]
RAW_OTHER = ['true', 'false', 'null', "fromJSON('null')", "fromJSON('true')", "''", "' '", "'it''s'",
             "'a  b'", "fromJSON('\"x\\ty\"')", "env.NOPE", "github.nope", "steps.nope.outputs.x",
             "fromJSON('[1]')[5]", "hashFiles('nope/**')", "hashFiles('nope-*.txt', 'also-none')",
             "toJSON(1.0)", "toJSON(fromJSON('1.0'))", "toJSON(1e21)", "toJSON(0.1)", "toJSON(-1.5)",
             "toJSON(fromJSON('1e-7'))", "toJSON(123456789012345678)", "toJSON(1e16)", "toJSON(fromJSON('1e16'))",
             "toJSON(fromJSON('0.30000000000000004'))", "toJSON(fromJSON('{\"b\":1,\"a\":2,\"B\":3}'))",
             "toJSON(fromJSON('[1.0,2.50,1e2]'))", "toJSON('é\u00e9\u2603')", "toJSON(fromJSON('\"\\u00e9\"'))",
             "toJSON(null)", "toJSON('')", "toJSON(true)", "toJSON(fromJSON('{}'))", "toJSON(fromJSON('[]'))"]
add('I', 'raw', 'safe', RAW_NUM + RAW_OTHER)
# number -> string inside functions
add('J', 'numstr', 'safe',
    [f"format('<{{0}}>', {v})" for v in RAW_NUM[:40]]
    + [f"join(fromJSON('[{v}]'), '|')" for v in ['1.0', '1e21', '0.1', '1e-7', '100', '1e16', '-0.0001', '1.5e300',
                                                  '123456789012345678', '0.30000000000000004', 'true,null,\"a\"']]
    + [f"contains({v}, '{n}')" for v, n in [('1e21', 'E+'), ('1e21', 'e+'), ('1.0', '.'), ('100', '1'),
                                             ('1e-7', 'E-'), ('0.1', '0.1'), ('1e16', 'E'), ('123456789012345678', '678'),
                                             ('123456789012345678', 'E'), ('fromJSON(\'1.0\')', '.0')]]
    + [f"startsWith({v}, '{n}')" for v, n in [('1.5', '1.'), ('-1', '-'), ('true', 'Tr'), ('null', ''),
                                               ('0.1', '.1'), ('1e3', '1000')]]
    + [f"endsWith({v}, '{n}')" for v, n in [('1.50', '5'), ('1.50', '0'), ('true', 'UE'), ('1e21', '21'),
                                             ('100', '00'), ('false', 'se')]])

# ---------- compares ----------
SVALS = ["''", "' '", "'0'", "'1'", "' 1 '", "'0x10'", "'0X10'", "'0x'", "'1e3'", "'+1'", "'-0'", "'.5'", "'1.'",
         "'abc'", "'true'", "'TRUE'", "'false'", "'null'", "'NaN'", "'Infinity'", "'-Infinity'", "'1_000'",
         "'1,000'", "'0b1'", "'0o7'", "'010'", "'1 2'", "fromJSON('\"\\t1\\n\"')", "'\u00a01'", "'١'",
         "'0x1F'", "'-0x10'", "' '", "'1e400'", "'0.1'"]
NRHS = ['0', '1', '16', '1000', '0.5', '10', '-16', '31', '0.1', 'true', 'false', 'null']
add('K', 'cmp', 'safe', [f'{p(a)} == {p(b)}' for a in SVALS for b in NRHS])
OTH = ['null', 'true', 'false', '0', '1', "''", "'a'", "fromJSON('[]')", "fromJSON('{}')", '-1', "'0'"]
add('L', 'cmp2', 'safe', [f'{p(a)} {op} {p(b)}' for a in OTH for b in OTH for op in ['==', '<', '>=']])
STRPAIRS = [("'a'", "'B'"), ("'B'", "'a'"), ("'a'", "'b'"), ("'10'", "'9'"), ("'abc'", "'ABC'"), ("'_'", "'a'"),
            ("'é'", "'f'"), ("'Z'", "'a'"), ("''", "'a'"), ("'a'", "'aa'"), ("'ß'", "'ss'"), ("'İ'", "'i'"),
            ("'10'", '9'), ("'abc'", '1'), ("'NaN'", '1'), ("'Infinity'", '1e308'), ("'-Infinity'", '-1e308'),
            ("'1e3'", '999'), ("' 2 '", '1'), ("'0x10'", '15'), ('true', 'false'), ('true', '0.5'),
            ("fromJSON('[]')", '1'), ("fromJSON('{}')", '0'), ('null', "''"), ('null', '-1'), ("'a'", 'null'),
            ("'abc'", "'abc'"), ("'A'", "'a'"), ("'a'", "'A'"), ('1', "'1.0'"), ("'1.0'", "'1'"),
            ("fromJSON('[]')", "fromJSON('[]')"), ("fromJSON('{}')", "fromJSON('{}')"),
            ('1.5', "'1.50'"), ('2', 'true'), ('false', "''"), ("'_'", "'A'"), ("'~'", "'z'"), ("'a b'", "'a'"),
            ("'abc'", "'abd'"), ("'Ab'", "'aC'")]
add('M', 'cmp3', 'safe', [f'{p(a)} {op} {p(b)}' for a, b in STRPAIRS for op in ['<', '<=', '>', '>=', '!=', '==']])

# ---------- source-guided: act coerceToNumber evaluates the string as an expression ----------
EV = ["'(1)'", "'1 && 2'", "'0 || 7'", "'fromJSON(''16'')'", "'strategy.job-index'", "'strategy.job-total'",
      "'(0x10)'", "'1 == 1'", "'''5'''", "'-(1)'", "'- 1'", "'format(''{0}'', 3)'", "'job-index'",
      "'( 2 )'", "'0x10 || 1'", "'true && 3'", "'strategy[''job-total'']'", "'env.NUM'", "'matrix.n'",
      "'hashFiles(''nope'')'", "'(-1)'", "'1.5 ) || ( 2'", "'[1]'", "'1)'"]
add('E', 'evalstr', 'safe', [f'{p(a)} {op} {p(b)}' for a in EV for op, b in
                              [('==', '1'), ('==', '2'), ('==', '3'), ('==', '5'), ('==', '7'), ('==', '16'),
                               ('==', '0'), ('==', '-1'), ('<', '100'), ('>', '-100')]])
NN = ['null', 'env.NOPE', 'steps.nope.outputs.a', 'github.nope', "fromJSON('null')", 'matrix.nope']
add('G', 'nullcmp', 'safe', [f'{p(a)} {op} {p(b)}' for a in NN[:4] for b in NN for op in ['!=', '<', '>', '<=', '==']]
    + [f"{p(a)} {op} {p(b)}" for a, b in [('null', 'false'), ('null', "''"), ('null', '0'), ("''", 'null'),
                                           ('false', 'null'), ('null', "fromJSON('[]')"), ("fromJSON('{}')", 'null')]
       for op in ['!=', '<', '>', '<=', '>=', '==']])
UNI = [("'\U0001F600'", "'�'"), ("'µ'", "'ž'"), ("'K'", "'k'"), ("'ſ'", "'s'"), ("'ǅ'", "'ǆ'"),
       ("'ı'", "'I'"), ("'i'", "'İ'"), ("'ß'", "'ẞ'"), ("'Ω'", "'ω'"), ("'Ω'", "'ω'"), ("'å'", "'Å'"),
       ("'_'", "'a'"), ("'['", "'a'"), ("'`'", "'A'"), ("'^'", "'z'"), ("'@'", "'`'"), ("'\U0001F600'", "'Ａ'"),
       ("'ÿ'", "'ž'"), ("'é'", "'F'")]
add('U', 'unicmp', 'safe', [f'{p(a)} {op} {p(b)}' for a, b in UNI for op in ['<', '>', '==']]
    + [f"contains({a}, {b})" for a, b in UNI] + [f"startsWith({a}, {b})" for a, b in UNI])

# ---------- logic ----------
LV = ["'a'", "''", '0', '1', 'null', 'true', 'false', "'0'", "'false'", "fromJSON('[]')", "fromJSON('{}')", '1.5',
      "' '", "'null'", '-1', "fromJSON('0')", "env.NOPE"]
add('N', 'not', 'safe', [f'toJSON(!{p(v)})' for v in LV] + [f'toJSON(!!{p(v)})' for v in LV])
add('O', 'andor', 'safe', [f'toJSON({p(a)} {op} {p(b)})' for a in LV[:13] for b in LV[:13] for op in ['&&', '||']])
add('Q', 'andor3', 'safe', ["toJSON('a' && 'b' || 'c')", "toJSON('' || 0 || null)", "toJSON(0 || '' || false)",
                            "toJSON(null || fromJSON('[1]'))", "toJSON(1 && 2 && 3)", "toJSON('x' && '' && 'y')",
                            "toJSON(!('a' && ''))", "toJSON(false || 'false')", "toJSON(true && 1.0)",
                            "toJSON(1.0 || 2)", "toJSON(fromJSON('1.0') && fromJSON('2.50'))", "'a' && 'b'",
                            "'' || 'x'", "0 || 1.0", "null || 1e21", "1 && fromJSON('0.1')", "false || 'it''s'",
                            "true && null", "null || null", "0 || ''"])

# ---------- functions ----------
add('F', 'func', 'safe', [
    "contains('abc', 'B')", "contains('ABC', 'b')", "contains(fromJSON('[1,2]'), '1')", "contains(fromJSON('[\"1\"]'), 1)",
    "contains(fromJSON('[true]'), 'true')", "contains(fromJSON('[\"true\"]'), true)", "contains(fromJSON('{\"a\":1}'), 'a')",
    "contains(123, '2')", "contains(1.50, '5')", "contains(null, '')", "contains('', '')", "contains(fromJSON('[null]'), null)",
    "contains(fromJSON('[null]'), '')", "contains(fromJSON('[[1]]'), fromJSON('[1]'))", "contains(fromJSON('[1.0]'), '1')",
    "contains(fromJSON('[1.0]'), '1.0')", "contains(fromJSON('[\"A\"]'), 'a')", "contains(fromJSON('[\"0x10\"]'), 16)",
    "contains(fromJSON('[16]'), '0x10')", "contains(fromJSON('[\"\"]'), null)", "contains(fromJSON('[0]'), false)",
    "contains(fromJSON('[0]'), '')", "contains(fromJSON('[1e21]'), '1e21')", "contains(fromJSON('[1e21]'), '1E+21')",
    "contains(true, 'ru')", "contains(null, 'null')", "contains('null', null)", "contains('a', fromJSON('[]'))",
    "contains(fromJSON('[\"a b\"]'), 'a')", "contains(fromJSON('[{}]'), fromJSON('{}'))",
    "startsWith('ABC', 'a')", "startsWith('abc', '')", "startsWith('', '')", "startsWith(null, null)",
    "startsWith(1.5, '1.')", "startsWith(fromJSON('[1]'), '')", "startsWith('Array', fromJSON('[]'))",
    "endsWith(true, 'UE')", "endsWith('abc', 'BC')", "endsWith('x', '')", "endsWith(1e21, '21')",
    "endsWith('ẞ', 'ß')", "startsWith('ǅ', 'ǆ')", "startsWith('ﬀ', 'ff')", "contains('Straße', 'SS')",
    "format('{{0}}')", "format('{{{0}}}', 'x')", "format('{0}{0}', 'a')", "format('{0}', 'a', 'extra')",
    "format('{10}{0}', 0,1,2,3,4,5,6,7,8,9,'ten')", "format('{11}', 0,1,2,3,4,5,6,7,8,9,10,'eleven')",
    "format('{0}', 1.0)", "format('{0}', true)", "format('{0}', null)", "format('{0}', 1e21)", "format('{0}', 0.1)",
    "format('{0}', fromJSON('0.30000000000000004'))", "format('{0}-{1}', null, '')", "format('')", "format('x')",
    "format('{0}', format('{{0}}'))", "format('{{}}')", "format('}}{{')", "format('{0}', '{1}', 'z')",
    "format('{1}{0}', 'a', 'b')", "format('{0}', -1.5)", "format('{0}', 123456789012345678)",
    "format('{0}', fromJSON('1e-7'))", "format('{0}', false)",
    "join(fromJSON('[1,2,3]'))", "join(fromJSON('[1,2,3]'), '')", "join(fromJSON('[1,2,3]'), null)",
    "join('abc')", "join('abc', '-')", "join(null)", "join(null, '-')", "join(1.5)", "join(true, '-')",
    "join(fromJSON('[[1,2],3]'), '-')", "join(fromJSON('[{\"a\":1},2]'), '-')", "join(fromJSON('[null,true,1.0]'), '-')",
    "join(fromJSON('{\"a\":1,\"b\":2}'), '-')", "join(fromJSON('[]'), '-')", "join(fromJSON('[\"\"]'), '-')",
    "join(fromJSON('[\"a\"]'), fromJSON('[1]'))", "join(fromJSON('[\"a\",\"b\"]'), 1.5)",
    "join(fromJSON('[\"a\",\"b\"]'), true)", "join(fromJSON('[\"a\",\"b\"]'), fromJSON('{}'))",
    "join(fromJSON('[1e21,0.1]'), ',')", "join(fromJSON('[\"a\",\"b\"]'), ', ')",
    "toJSON(fromJSON('{\"z\":1,\"a\":{\"y\":2,\"b\":3}}'))", "toJSON(fromJSON('[1,[2,[3]]]'))",
    "toJSON(fromJSON('{\"a\":null}'))", "toJSON(fromJSON('\"\\u0001\\u001f\\u007f\"'))", "toJSON('\\')",
    "toJSON('\"')", "toJSON(fromJSON('9007199254740993'))", "toJSON(fromJSON('-1e-7'))", "toJSON(1.0e2)",
    "toJSON(fromJSON('[0.1,0.2,0.30000000000000004]'))", "toJSON(fromJSON('1.5e300'))",
    "toJSON(fromJSON('12345678901234567890'))", "toJSON(fromJSON('{\"\":1}'))",
    "fromJSON('1e3')", "fromJSON('1.0')", "fromJSON(' 1 ')", "fromJSON('true')", "fromJSON('null')", "fromJSON('\"\"')",
    "fromJSON('-0.5')", "fromJSON('[1,2]')[1]", "fromJSON('{\"a\":{\"b\":[10,20]}}').a.b[1]", "fromJSON('\"a\\\\u0041\"')",
    "fromJSON('\"\\u0041\"')", "fromJSON('1E+2')", "fromJSON('1e-2')", "toJSON(fromJSON('\"\\ud83d\\ude00\"'))",
    "fromJSON(toJSON(1.0))", "fromJSON(toJSON('x'))", "fromJSON('\"1\"') == 1", "fromJSON('1') == '1'",
])

# ---------- filters / index ----------
O1 = "fromJSON('{\"b\":{\"id\":2,\"x\":[1,2]},\"a\":{\"id\":1,\"x\":[3]},\"c\":5}')"
A1 = "fromJSON('[{\"id\":1,\"t\":[\"x\",\"y\"]},{\"id\":2,\"t\":[\"z\"]},{\"nid\":3},7,null]')"
add('P', 'filter', 'safe', [f'toJSON({e})' for e in [
    f'{A1}.*.id', f'{A1}.*.t', f'{A1}.*.t.*', f'{A1}.*.t[0]', f'{A1}.*.nope', f'{A1}[0].*', f'{A1}.*.*',
    f'{O1}.*.id', f'{O1}.*.x', f'{O1}.*.x.*', f'{O1}.*.*', f'{O1}.c.*', f'{O1}.c.x', f'{O1}.*.x[0]',
    "fromJSON('null').*", "fromJSON('null').a", "fromJSON('null')[0]", "fromJSON('5').*", "fromJSON('\"abc\"').*",
    "fromJSON('[1,2]')['0']", "fromJSON('[1,2]')['1']", "fromJSON('[1,2]')[' 1']", "fromJSON('[1,2]')['0x1']",
    "fromJSON('[1,2]')[true]", "fromJSON('[1,2]')[false]", "fromJSON('[1,2]')[null]", "fromJSON('[1,2]')[1.9]",
    "fromJSON('[1,2]')[5]", "fromJSON('[1,2]')[-0]", "fromJSON('[1,2]')['a']", "fromJSON('[1,2]')['1e0']",
    "fromJSON('{\"0\":\"z\",\"1.5\":\"w\"}')[0]", "fromJSON('{\"0\":\"z\",\"1.5\":\"w\"}')[1.5]",
    "fromJSON('{\"0\":\"z\",\"true\":\"t\"}')[true]", "fromJSON('{\"null\":\"n\"}')[null]",
    "fromJSON('\"abc\"').length", "fromJSON('\"abc\"')[0]", "fromJSON('\"abc\"').x", "fromJSON('[1,2]').length", "fromJSON('{\"A\":1}').a",
    "fromJSON('{\"a\":1}')['A']", "fromJSON('[[1,2],[3,4]]').*[1]", "fromJSON('[[1,2],[3,4]]')[1][0]",
    "fromJSON('[[1,2],[3,4]]').*.*", "github.event.commits.*.nope", "toJSON(fromJSON('[]').*)",
    "fromJSON('{}').*", "fromJSON('[]').*.x", "fromJSON('[{\"a\":[]}]').*.a.*",
    "fromJSON('{\"a b\":1}')['a b']", "fromJSON('{\"a-b\":1}').a-b", "fromJSON('{\"a_b\":1}').a_b",
    "fromJSON('[1,2,3]')[fromJSON('[1]')]", "fromJSON('[1,2,3]')[fromJSON('{}')]",
]])

# ---------- risky: one step each ----------
add('R', 'risky', 'risky', [
    "fromJSON('')", "fromJSON(' ')", "fromJSON('01')", "fromJSON('[1,]')", "fromJSON('{a:1}')", "fromJSON('''a''')",
    "fromJSON('TRUE')", "fromJSON('True')", "fromJSON('nul')", "fromJSON('1 2')", "fromJSON('[1] x')",
    "fromJSON('\"\\x\"')", "fromJSON('1.')", "fromJSON('-')", "fromJSON('\"a')", "fromJSON('{\"a\":1}}')",
    "fromJSON('1e')", "fromJSON('--1')", "fromJSON('[')", "fromJSON(null)", "fromJSON('{\"a\" 1}')",
    "fromJSON('[1]')", "fromJSON('{\"a\":1}')", "fromJSON('[]')", "github.event.commits", "github",
    "fromJSON('[[1]]').*", "format('{0}', fromJSON('[1]'))", "format('{0}', fromJSON('{}'))",
    "join(fromJSON('[[1],[2]]'))", "'' || fromJSON('[1]')", "hashFiles(1)",
    "hashFiles('[')", "fromJSON('\"\\u12\"')", "fromJSON('0x10')", "fromJSON('Infinity')", "fromJSON('NaN')",
    "fromJSON('+1')", "fromJSON('.5')", "fromJSON('1e400')",
])

# ---------- load-time candidates: one workflow file each ----------
add('Z', 'load', 'load', ["format('{0}{1}', 'a')", "format('}')", "format('{')", "format('{0}')", "format('{a}', 1)",
                          "contains(fromJSON('[1]'))", "toJSON(fromJSON('[1]'), 1)", "fromJSON('1', '2')",
                          "startsWith('a')", "hashFiles()", "format('{0}', 'a', fromJSON('['))",
                          "format('{2}', 'a', 'b')", "'abc'.length", "'abc'[0]", "'abc'.*", "(1.5).x",
                          "null.x", "true[0]"])

# ---------- write ----------


def yq(s):
    return json.dumps(s, ensure_ascii=False)


def head(name, jobname=None):
    return [f'name: {name}', 'on: push', 'env:', '  NUM: "5"', 'jobs:']


def job(lines, jid, steps):
    lines += [f'  {jid}:', '    strategy:', '      fail-fast: false', '      matrix:',
              '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
              '    defaults:', '      run:', '        shell: bash', '    steps:']
    lines += steps


PRINT = ('v="${!k}"; v="${v//$\'\\r\'/\\\\r}"; v="${v//$\'\\n\'/\\\\n}"; echo "DIFF::$k=[$v]"')


def safe_steps(ids):
    out = []
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        out.append(f'      - name: chunk {i // 40}')
        out.append('        env:')
        for cid in chunk:
            out.append(f'          {cid}: {yq("${{ " + cases[cid][2] + " }}")}')
        out.append('        run: |')
        out.append(f'          for k in {" ".join(chunk)}; do {PRINT}; done')
    return out


def risky_steps(ids):
    out = []
    for cid in ids:
        out += [f'      - id: s{cid.lower()}', '        continue-on-error: true', '        env:',
                f'          V: {yq("${{ " + cases[cid][2] + " }}")}',
                f'        run: k=V; v="$V"; v="${{v//$\'\\n\'/\\\\n}}"; echo "DIFF::{cid}=[$v]"']
    out += ['      - name: outcomes', '        if: always()', '        run: |']
    for cid in ids:
        out.append(f'          echo "DIFF::{cid}.o=${{{{ steps.s{cid.lower()}.outcome }}}}"')
    return out


def write(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def fixture_expr():
    fx = os.path.join(ROOT, 'fixtures', 'yw-expr1')
    shutil.rmtree(fx, ignore_errors=True)
    groups = {}
    for cid, (g, kind, e) in cases.items():
        groups.setdefault((g, kind), []).append(cid)
    files = {'raw': ['raw', 'numstr'], 'cmp': ['cmp', 'cmp2'], 'cmp3': ['cmp3', 'evalstr', 'nullcmp', 'unicmp'], 'logic': ['not', 'andor', 'andor3'],
             'func': ['func', 'filter'], 'risky': ['risky']}
    for fname, gs in files.items():
        lines = head(fname)
        for g in gs:
            for (gg, kind), ids in groups.items():
                if gg != g:
                    continue
                job(lines, g, safe_steps(ids) if kind == 'safe' else risky_steps(ids))
        write(os.path.join(fx, '.github', 'workflows', f'{fname}.yml'), lines)
    ld = os.path.join(ROOT, 'fixtures', 'yw-ld1')
    shutil.rmtree(ld, ignore_errors=True)
    for cid in groups.get(('load', 'load'), []):
        lines = head('ld-' + cid)
        job(lines, 'ld', risky_steps([cid]))
        write(os.path.join(ld, '.github', 'workflows', f'ld-{cid.lower()}.yml'), lines)
    write(os.path.join(ld, 'README.md'), ['YW load-time expression cases, one per file (run per file).'])
    write(os.path.join(fx, 'README.md'), ['YW expression coercion cases. Generated by findings/yw_gen.py.'])
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)


if __name__ == '__main__':
    fixture_expr()
    with open(os.path.join(ROOT, 'findings', 'yw_cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print(len(cases), 'cases')
