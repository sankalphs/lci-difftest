#!/usr/bin/env python3
"""VO: generated expression cases in step env: values (compose atoms at depth 2-3).

  python findings/vo_gen.py [fixture-name] [seed]

Writes fixtures/<name> (one workflow, one job, matrix ubuntu+windows) and findings/vo_cases.json
({id: [group, expr]}). Each case is one env var V<id>; a chunk step prints DIFF::<id>=[value].
Every chunk step has continue-on-error, so one failing case loses only its chunk.
Case ids are a hash of the expression text, so ids stay the same across runs.
"""
import hashlib
import json
import os
import random
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'vo-gen1'
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1
rnd = random.Random(SEED)

WF_ENV = {
    'ES': 'abc', 'E1': '1', 'ESP': ' 1 ', 'EHX': '0x10', 'EE3': '1e3', 'EEM': '', 'ETR': 'true',
    'EINF': 'Infinity', 'EZ': '0', 'EUP': 'ABC',
    'EJA': '[1,"a",null,true,{"y":2}]', 'EJO': '{"a":1,"b":"x","c":null}',
}

PRIM = [
    'null', 'true', 'false', '0', '1', '-1', '1.5', '1e3', '0x10', '2147483648', '0.1',
    "''", "' '", "'a'", "'A'", "'abc'", "'ABC'", "'1'", "' 1 '", "'0x10'", "'1e3'", "'Infinity'",
    "'-Infinity'", "'NaN'", "'true'", "'TRUE'", "'false'", "'null'", "'0'", "'1.0'", "'01'", "'-1'",
    'env.ES', 'env.E1', 'env.ESP', 'env.EHX', 'env.EE3', 'env.EEM', 'env.ETR', 'env.EINF', 'env.EZ',
    'env.ENOPE',
    "fromJSON('1')", "fromJSON('\"1\"')", "fromJSON('null')", "fromJSON('true')", "fromJSON('1.5')",
    "fromJSON('1e3')", "fromJSON('0')", "fromJSON('\"\"')", "fromJSON('\"abc\"')",
]
COLL = [
    "fromJSON('[]')", "fromJSON('[1]')", "fromJSON('{}')", "fromJSON('{\"a\":1}')", 'fromJSON(env.EJA)',
    'fromJSON(env.EJO)', "fromJSON('[\"abc\",1]')", "fromJSON('[[1],[2]]')",
]
ATOMS = PRIM + COLL

# Wrappers W(x): forms that keep or derive the value of x through another code path.
WRAP = [
    '{x}', '({x})', '!{x}', '!!{x}', '({x} || null)', '(null || {x})', '(true && {x})', '({x} && true)',
    'fromJSON(toJSON({x}))', "format('{{0}}', {x})", 'join({x})', "fromJSON(format('[{{0}}]', toJSON({x})))[0]",
    "fromJSON(format('{{0}}\"k\":{{1}}{{2}}', '{{', toJSON({x}), '}}')).k",
    "fromJSON(format('{{0}}\"k\":{{1}}{{2}}', '{{', toJSON({x}), '}}'))['K']",
    'FROMJSON ( TOJSON ( {x} ) )', "Format ( '{{0}}' , {x} )", '(({x}))',
]
OPS = ['==', '!=', '<', '<=', '>', '>=']

cases = {}


def add(group, expr):
    cid = hashlib.sha1(expr.encode()).hexdigest()[:7].upper()
    cases.setdefault('V' + cid, [group, expr])


def w(form, x):
    return form.format(x=x)


# Controls: each wrapper of each atom alone, raw and as toJSON.
for form in WRAP:
    for a in ATOMS:
        e = w(form, a)
        add('ctl', e)
        if form in ('!{x}', '({x} || null)', '(null || {x})', '({x} && true)', 'fromJSON(toJSON({x}))', 'join({x})'):
            add('ctlj', f'toJSON({e})')
for a in ATOMS:
    add('ctlj', f'toJSON({a})')

# Flat compares of every atom pair for each operator (sampled), atoms unwrapped.
pairs = [(a, b) for a in ATOMS for b in ATOMS]
rnd.shuffle(pairs)
for a, b in pairs[:500]:
    add('flat', f'{a} {rnd.choice(OPS)} {b}')

# Compares with wrapped operands (depth 2-3).
for _ in range(800):
    a, b = rnd.choice(ATOMS), rnd.choice(ATOMS)
    fa, fb = rnd.choice(WRAP), rnd.choice(WRAP)
    add('wcmp', f'{w(fa, a)} {rnd.choice(OPS)} {w(fb, b)}')

# Compares inside function arguments and logical operands.
for _ in range(300):
    a, b = rnd.choice(ATOMS), rnd.choice(ATOMS)
    c = f'{a} {rnd.choice(OPS)} {b}'
    form = rnd.choice([
        "format('{{0}}', {c})", 'toJSON({c})', "contains({c}, 'ru')", "join(fromJSON('[1,2]'), {c})",
        '!({c})', '({c}) || \'Z\'', '({c}) && \'Z\'', "startsWith({c}, 't')", "endsWith({c}, 'E')",
        "format('{{0}}{{1}}', {c}, 'x')", "fromJSON('[10,20]')[{c}]", "fromJSON('{{\"true\":1,\"false\":0}}')[{c}]",
        'contains(fromJSON(\'[true]\'), {c})', '\'Z\' || ({c})', 'null && ({c})', '!!({c})',
    ])
    add('incmp', form.format(c=c))

# Function compositions.
FUN = [
    'contains({a}, {b})', 'startsWith({a}, {b})', 'endsWith({a}, {b})', "join({a}, {b})", 'format({a}, {b})',
    "contains(format('{{0}}', {a}), {b})", 'contains(toJSON({a}), {b})', 'startsWith(join({a}), {b})',
    'endsWith(toJSON({a}), {b})', "contains(join({a}, ','), {b})", 'contains({a}, toJSON({b}))',
    "contains(fromJSON(format('[{{0}}]', toJSON({a}))), {b})", 'join(fromJSON(format(\'[{{0}},{{1}}]\', toJSON({a}), toJSON({b}))), \'|\')',
]
for _ in range(400):
    a, b = rnd.choice(ATOMS), rnd.choice(ATOMS)
    if rnd.random() < 0.3:
        a = w(rnd.choice(WRAP), a)
    add('fun', rnd.choice(FUN).format(a=a, b=b))

# Strings that hold operator or function text, used as values, args and keys.
TXT = ["'a == b'", "'fromjson('", "'fromJSON(''1'')'", "'1 == 1'", "'!'", "'||'", "'&&'", "''''", "'['",
       "'.*'", "'*'", "'a.b'", "'{0}'", "'()'", "'env.ES'", "'null'", "'hashfiles'", "'true && false'", "'x'"]
for t in TXT:
    for form in ["format('{{0}}', {t})", 'toJSON({t})', "contains({t}, '=')", "startsWith({t}, 'FROM')",
                 '{t} == {t}', "{t} < 'b'", '{t} == 1', '!{t}', "join(fromJSON('[1,2]'), {t})",
                 "fromJSON('{{\"a == b\":1,\"a.b\":2,\"*\":3,\"[\":4,\"null\":5,\"x\":6,\"{{0}}\":7}}')[{t}]",
                 'fromJSON(toJSON({t}))', "format({t}, 'Q')", "contains(fromJSON('[\"a == b\",\"x\"]'), {t})",
                 "{t} || 'Z'", 'env[{t}]']:
        add('txt', form.format(t=t))

# Property and index access.
SRC = ["fromJSON('[1,2,3]')", "fromJSON('[{\"y\":1},2,\"s\",null,[{\"y\":3}],{\"y\":[4]},{\"Y\":5}]')",
       "fromJSON('{\"a.b\":1,\"a\":{\"b\":2},\"0\":\"z\",\"1.5\":\"f\",\"true\":\"t\",\"null\":\"n\",\"\":\"e\"}')",
       'fromJSON(env.EJA)', 'fromJSON(env.EJO)', "fromJSON('\"abc\"')", "fromJSON('[[1,2],[3,[4]]]')",
       "fromJSON('null')", "fromJSON('1')", "fromJSON('true')"]
IDX = ['[0]', '[1]', "['0']", "['1']", '[-1]', '[1.5]', '[0.5]', "['1.5']", '[true]', '[false]', '[null]',
       "['']", "['a.b']", '.a.b', '.a', "['a']", "['A']", '.y', '.*', '.*.y', '.*.*', '.*[0]', '[0].y', '.*.Y',
       '[1 == 1]', '[!0]', "[format('{0}', 1)]", '[toJSON(0)]', "[fromJSON('0')]", '[env.E1]', '[env.EZ]',
       '[env.ESP]', '[env.EHX]', '[env.EE3]', '[env.ENOPE]', '[2147483648]', '[1e0]', '[0x1]', "[' 1 ']",
       "['01']", "['+1']", '[-0.5]', "['-0']", '.length', '[1][0]', '.*.length', "['*']", '.ES', '[\'ES\']',
       "['es']", '.ENOPE.x', '.*[1]', '.*.a']
for s in SRC:
    for ix in IDX:
        e = s + ix
        add('idx', e)
        if '*' in ix:
            add('idxj', f'toJSON({e})')

# Odd spacing and name case around calls and brackets.
SP = ["FROMJSON ( '[1,2]' ) [ 0 ]", "fromjson('[1,2]') [1]", "FromJson( '{\"a\":{\"b\":3}}' ) . a . b",
      "fromJSON('{\"a\":[5]}') ['a'] [0]", "JOIN ( fromJSON('[1,2]') , '-' )", "CONTAINS ( 'abc' , 'B' )",
      "StartsWith( 'abc','A' )", "TOJSON ( fromJSON('[1]') )", "ENDSWITH ( 'abc' , 'C' )",
      "FORMAT( '{0}-{1}' , 'a' , 'b' )", "fromJSON ( env.EJO ) . B", "fromJSON(env.EJA) . * . y",
      "fromJSON(env.EJA)[ 4 ].y", "env . ES", "ENV.ES", "env['ES']", "env [ 'es' ]", "( env.ES ) == 'ABC'",
      "! env.ES", "!  ( env.EEM )", "env.E1 == ( 1 )", "fromJSON( '[1,2]' )[ fromJSON( '1' ) ]",
      "toJSON( fromJSON( '{\"b\":1,\"a\":2}' ) )", "format( '{0}' , fromJSON( '1.50' ) )",
      "fromJSON('[1,2]') [ '1' ]", "1 ==1", "1==1", "'a'=='A'", "!true==false", "!1==0", "!'' == !null",
      "!env.EEM == true", "!fromJSON('[]') == false", "!fromJSON('0') == 1"]
for e in SP:
    add('sp', e)
    add('spj', f'toJSON({e})')

# Precedence: ! binds tighter than compare, compare tighter than && and ||.
PREC = ['!1 == 0', '!0 == 1', '!(1 == 0)', "!'a' == false", "1 == 1 && 'x'", "1 == 0 || 'y'",
        "0 || 1 == 1", "'' && 1 == 1", "'' || 'a' == 'A'", "'q' || 'a' == 'b'", "true && 2 > 1 || 'n'",
        "false || 2 < 1 && 'n'", "(false || 2) < 1", "null || null == 0", "!null == !0", "!!'0' == true",
        "1 < 2 && 3", "1 > 2 || 3", "(1 < 2) && (3)", "!(1 < 2 && 3)", "!1 < 2", "!(1 < 2)", "!-1 == false",
        "-1 < 0 == true", "!'false' == false", "!!fromJSON('[]') && !!fromJSON('{}')"]
for e in PREC:
    if '== true' in e and e.count('==') + e.count('<') > 1:
        continue  # a == b == c is #212
    add('prec', e)
    add('precj', f'toJSON({e})')


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = ('v="${!k}"; v="${v//$\'\\r\'/\\\\r}"; v="${v//$\'\\n\'/\\\\n}"; echo "DIFF::$k=[$v]"')


def build():
    fx = os.path.join(ROOT, 'fixtures', NAME)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    lines = [f'name: {NAME}', 'on: push', 'env:']
    for k, v in WF_ENV.items():
        lines.append(f'  {k}: {yq(v)}')
    lines += ['jobs:', '  vo:', '    strategy:', '      fail-fast: false', '      matrix:',
              '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
              '    defaults:', '      run:', '        shell: bash', '    steps:']
    ids = sorted(cases, key=lambda c: (cases[c][0], c))
    per = 30
    for i in range(0, len(ids), per):
        chunk = ids[i:i + per]
        lines += [f'      - name: c{i // per:03d}', '        if: always()', '        continue-on-error: true', '        env:']
        for cid in chunk:
            lines.append(f'          {cid}: {yq("=${{ " + cases[cid][1] + " }}")}')
        lines += ['        run: |', f'          for k in {" ".join(chunk)}; do {PRINT}; done']
    lines += ['      - name: planted red', '        if: always()', '        run: exit 3']
    with open(os.path.join(fx, '.github', 'workflows', 'vo.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write('VO generated expression cases. Generated by findings/vo_gen.py.\n')
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    return len(ids), (len(ids) + per - 1) // per


if __name__ == '__main__':
    n, steps = build()
    with open(os.path.join(ROOT, 'findings', 'vo_cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print(n, 'cases', steps, 'steps')
