#!/usr/bin/env python3
"""VP round 1: rewrite paths VO did not test. Each outer form puts an inner construct (that needs another lci
rewrite) into a part that one lci rewrite evaluates with plain act: operandKind receivers (floatIndexes,
stringIndexes), the wildcards chain index, nullCompares operands, structTruthy chains, envFix indexes,
funcCalls arguments, and parts holding a lazy format() error (hashFiles text, skipEval).

  python findings/vp_gen1.py [fixture-name]

Writes fixtures/<name> and findings/vp_cases1.json. Marker DIFF::<id>=[=<value>], 8 cases per step.
"""
import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'vp-gen1b'
WF_ENV = {'E1': '1', 'E15': '1.5', 'EA': 'a', 'EC': 'upper'}

# Inner constructs. Bool: GitHub value differs from act's plain value.
B = {
    'b1': "'_' < 'a'",                       # GH false, act true
    'b2': "'+1' == 1",                       # GH true, act false
    'b3': "null != null",                    # GH false, act true
    'b4': "'(1)' == 1",                      # GH false, act true
    'b5': "startsWith(fromJSON('[1]'), 'arr')",  # GH false, act true? (funcCalls)
    'b6': "contains('\u03a3', '\u03c2')",    # GH true, act false (funcCalls fold)
    'b7': "fromJSON('[0,1]')[1.5] == 1",     # GH true (float index in a compare operand)
    'b8': "fromJSON('[1]') == fromJSON('[1]')",  # GH false, act fails
    'b9': "fromJSON('{}') != fromJSON('{}')",    # GH true, act fails
    't1': "steps.st",                        # GH truthy object, act struct (falsy)
    't2': "job",
    't3': "!steps.st",                       # GH false
    't4': "github",
    't5': "(steps.st)",
}
# Numbers: GitHub value 1.
N = {
    'n1': "fromJSON('[0,1]')[1.5]",
    'n2': "fromJSON('[0,1]')[true]",
    'n3': "fromJSON('{\"1\":1}')[1]",
    'n4': "fromJSON('[0,1]')[env.E1]",
    'n5': "fromJSON('{\"a\":0,\"A\":1}').a",
    'n6': "('_' < 'a' && 0 || 1)",
    'n7': "fromJSON('[0,1,]')[1]",
    'n8': "fromJSON('[0,1]')['1']",
}
# Strings: GitHub value '1'.
S = {
    's1': "format('{0}', fromJSON('[0,1]')[1.5])",
    's2': "fromJSON('{\"a\":\"0\",\"A\":\"1\"}').a",
    's3': "('_' < 'a' && '0' || '1')",
    's4': "fromJSON('[\"0\",\"1\"]')[1.5]",
    's5': "format('{0}', fromJSON('0.99999999999999994'))",
    's6': "fromJSON('[\"0\",\"1\",]')[1]",
    's7': "join(fromJSON('[\"1\"]'), fromJSON('[]'))",
}
# Collections: GitHub value [3,4] (c5/c10 pick between an object and an array).
C = {
    'c1': "fromJSON('[[1,2],[3,4]]')[1.5]",
    'c2': "('_' < 'a' && fromJSON('[1,2]') || fromJSON('[3,4]'))",
    'c3': "fromJSON('{\"a\":[1,2],\"A\":[3,4]}').a",
    'c4': "fromJSON('[[1,2],[3,4]]')[env.E1]",
    'c5': "('_' < 'a' && fromJSON('{\"1\":\"o\",\"1.5\":\"o\",\"true\":\"o\"}') || fromJSON('[3,4]'))",
    'c6': "fromJSON('[[1,2],[3,4],]')[1]",
    'c7': "fromJSON('[[1,2],[3,4]]')['1']",
    'c8': "fromJSON('[[1,2],[3,4]]')[true]",
    'c9': "((true || format('{', 1)) && fromJSON('[3,4]'))",
    'c10': "('+1' == 1 && fromJSON('[3,4]') || fromJSON('{\"1\":\"o\",\"1.5\":\"o\",\"true\":\"o\"}'))",
}

OB = {  # bool slot
    'fi': "fromJSON('[10,20]')[{x} && 1.5 || 0.5]",                                   # #522 reference
    'wc': "toJSON(fromJSON('[[10,20],[30,40]]').*[{x} && 1 || 0])",                    # wildcards chain index
    'wf': "toJSON(fromJSON('[[10,20],[30,40]]').*[{x} && 1.5 || 0.5])",
    'sr': "({x} && fromJSON('{{\"1\":\"o\"}}') || fromJSON('[10,20]'))[env.E1]",       # stringIndexes operandKind
    'fr': "({x} && fromJSON('{{\"1.5\":\"o\"}}') || fromJSON('[10,20]'))[1.5]",        # floatIndexes operandKind
    'fR': "({x} && fromJSON('[10,20]') || fromJSON('{{\"1.5\":\"o\"}}'))[1.5]",
    'br': "({x} && fromJSON('{{\"true\":\"o\"}}') || fromJSON('[10,20]'))[true]",
    'bR': "({x} && fromJSON('[10,20]') || fromJSON('{{\"true\":\"o\"}}'))[true]",
    'nr': "({x} && fromJSON('{{\"1\":\"o\"}}') || fromJSON('[10,20]'))[null]",
    'ar': "({x} && fromJSON('[10,20]') || fromJSON('{{\"a\":\"o\"}}'))['a']",           # arrayProperties (sub)
    'st': "(steps[{x} && 'st' || 'nope'] && 'Y' || 'N')",                              # structTruthy
    'ev': "env[{x} && 'E1' || 'e1']",                                                   # envFix (Linux)
    'fm': "format('{{0}}', {x})",                                                         # funcCalls (sub)
    'cp': "({x}) == true",                                                              # nullCompares (#467)
}
ON = {  # number slot (GitHub 1)
    'ix': "fromJSON('[10,20]')[{x}]",                                                  # #523 reference
    'fr': "fromJSON('[{{\"1.5\":\"o\"}},[10,20]]')[{x}][1.5]",
    'br': "fromJSON('[{{\"true\":\"o\"}},[10,20]]')[{x}][true]",
    'sr': "fromJSON('[{{\"1\":\"o\"}},[10,20]]')[{x}][env.E1]",
    'wc': "toJSON(fromJSON('[[10,20],[30,40]]').*[{x}])",
    'cs': "{x} == '1'",
    'fm': "format('{{0}}', {x})",
    'ev': "env[format('E{{0}}', {x})]",
    'ok': "fromJSON('{{\"1\":\"one\",\"0\":\"zero\"}}')[{x}]",
}
OS = {  # string slot (GitHub '1')
    'ix': "fromJSON('[10,20]')[{x}]",
    'ev': "env[format('E{{0}}', {x})]",
    'eV': "env[format('{{0}}', 'E') && format('E{{0}}', {x})]",
    'wc': "toJSON(fromJSON('[[10,20],[30,40]]').*[{x}])",
    'cn': "{x} == 1",
    'ok': "fromJSON('{{\"1\":\"one\"}}')[{x}]",
    'sr': "fromJSON('[{{\"1\":\"o\"}},[10,20]]')[{x}][env.E1]",
}
OC = {  # collection slot (GitHub [3,4])
    'f': "{x}[1.5]",
    'b': "{x}[true]",
    's': "{x}[env.E1]",
    'l': "{x}['1']",
    'n': "{x}[null]",
    'j': "toJSON({x})",
    'c': "contains({x}, 4)",
    'i': "{x}[1]",
    'g': "({x})[1.5]",
    'w': "toJSON({x}.*)",
    'p': "toJSON({x}.length)",
    'k': "{x} && 'Y' || 'N'",
}
# Lazy format() error (hashFiles text) inside a part that a later rewrite skips.
LAZY = [
    "fromJSON('[10,20]')[true || format('{', 1)]",
    "fromJSON('[10,20]')[(true || format('{', 1)) && 1.5]",
    "fromJSON('[10,20]')[(false && format('{', 1)) || 1.5]",
    "fromJSON('[10,20]')[(true || format('{', 1)) && '1']",
    "fromJSON('[10,20]')[(true || format('{', 1)) && env.E1]",
    "fromJSON('[10,20]')[(true || format('{0:x}', 1)) && 1.5]",
    "fromJSON('[10,20]')[(true || format('{1}', 1)) && 1.5]",
    "fromJSON('{\"1.5\":\"o\",\"1\":\"one\"}')[(true || format('{', 1)) && 1.5]",
    "fromJSON('{\"true\":\"o\",\"1\":\"one\"}')[true || format('{', 1)]",
    "fromJSON('[10,20]')[(true || format('{', 1)) && null]",
    "((true || format('{', 1)) && 'a') > '_'",
    "((true || format('{', 1)) && '+1') == 1",
    "((true || format('{', 1)) && null) != null",
    "((true || format('{', 1)) && fromJSON('[1]')) == fromJSON('[1]')",
    "toJSON(((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]')).*)",
    "((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]'))[1.5][0]",
    "((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]'))[true][0]",
    "((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]'))[env.E1][0]",
    "((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]'))['1'][0]",
    "toJSON(((true || format('{', 1)) && fromJSON('[10,20]')).length)",
    "(true || format('{', 1)) && steps.st && 'Y' || 'N'",
    "(true || format('{', 1)) && (steps.st) && 'Y' || 'N'",
    "!((true || format('{', 1)) && steps.st)",
    "!((true || format('{', 1)) && job)",
    "join(((true || format('{', 1)) && fromJSON('{\"a\":1}')), '-')",
    "contains(((true || format('{', 1)) && fromJSON('{\"a\":1}')), 'a')",
    "startsWith(((true || format('{', 1)) && fromJSON('[1]')), 'arr')",
    "toJSON(((true || format('{', 1)) && '<'))",
    "fromJSON((true || format('{', 1)) && '{\"a\":0,\"A\":1}').a",
    "fromJSON((true || format('{', 1)) && '[1,2,]')[1]",
    "contains(((true || format('{', 1)) && '\u03a3'), '\u03c2')",
    "format('{0}', ((true || format('{', 1)) && fromJSON('{\"a\":1}')))",
]

# structTruthy matcher shapes (GH: every object is truthy).
T = [
    "(steps).st && 'Y' || 'N'", "(job) && 'Y' || 'N'", "(steps.st) && 'Y' || 'N'", "steps['st'] && 'Y' || 'N'",
    "(steps)['st'] && 'Y' || 'N'", "!(job)", "!!steps.st", "!(steps.st)", "!steps['ST']", "(github) && 'Y' || 'N'",
    "!github", "toJSON(!job)", "steps.st.outputs && 'Y' || 'N'", "(true && steps.st) && 'Y' || 'N'",
    "(steps.st || 'N') && 'Y' || 'N'", "(false || steps.st) && 'Y' || 'N'", "format('{0}', steps.st && 'Y' || 'N')",
    "contains(steps.st && 'Y' || 'N', 'Y')", "(steps.st && job) && 'Y' || 'N'", "(job.services || job) && 'Y' || 'N'",
    "fromJSON('[10,20]')[!steps.st]", "fromJSON('[10,20]')[!!steps.st]", "(!steps.st) == false",
    "steps.st == steps.st", "(steps.st && 'a') == 'A'", "(steps.st && 'a') > '_'", "(job && '+1') == 1",
    "toJSON(fromJSON('[[10,20],[30,40]]').*[steps.st && 1 || 0])", "fromJSON('[10,20]')[job && 1.5 || 0.5]",
    "fromJSON('[10,20]')[steps.st && env.E1 || '0']", "(steps.st && fromJSON('[10,20]') || fromJSON('{\"1.5\":\"o\"}'))[1.5]",
    "(job && fromJSON('[10,20]') || fromJSON('{\"1\":\"o\"}'))[env.E1]", "toJSON((job && fromJSON('[[1,2]]') || fromJSON('[[3,4]]')).*)",
    "strategy && 'Y' || 'N'", "runner && 'Y' || 'N'", "(runner) && 'Y' || 'N'", "matrix && 'Y' || 'N'",
    "github.event && 'Y' || 'N'", "steps && 'Y' || 'N'", "needs && 'Y' || 'N'", "!needs", "!strategy", "!runner",
]
# env keys that differ in case only (EC/ec): mangled names on Linux (envFix).
E = [
    "env.EC", "env.ec", "env['Ec']", "env[format('{0}', 'EC')]", "env[format('{0}', 'ec')]",
    "env[('_' < 'a') && 'EC' || 'ec']", "env['_' < 'a' && 'EC' || 'ec']", "env[fromJSON('[\"EC\",\"ec\"]')[1.5]]",
    "env[fromJSON('{\"a\":\"EC\",\"A\":\"ec\"}').a]", "env[fromJSON('[\"EC\",\"ec\"]')[env.E1]]",
    "toJSON(fromJSON(toJSON(env)).ec)", "(env).ec", "(env)['ec']", "fromJSON(toJSON(env))['EC']",
    "contains(toJSON(env), 'lower')", "env.ec == 'lower'", "env[env.EA == 'A' && 'EC' || 'ec']",
    "format('{0}{1}', env.EC, env.ec)", "join(fromJSON(format('[\"{0}\",\"{1}\"]', env.EC, env.ec)), '-')",
    "env[format('E{0}', 'C')] == 'upper'", "env[steps.st && 'ec' || 'EC']",
]
SOLO = {"((true || format('{', 1)) && fromJSON('[1]')) == fromJSON('[1]')"}

cases = {}


def add(group, expr):
    cid = 'P' + hashlib.sha1(expr.encode()).hexdigest()[:7].upper()
    cases.setdefault(cid, [group, expr])


for on, o in OB.items():
    for k, x in B.items():
        add(f'B.{on}.{k}', o.format(x=x))
for on, o in ON.items():
    for k, x in N.items():
        add(f'N.{on}.{k}', o.format(x=x))
for on, o in OS.items():
    for k, x in S.items():
        add(f'S.{on}.{k}', o.format(x=x))
for on, o in OC.items():
    for k, x in C.items():
        add(f'C.{on}.{k}', o.format(x=x))
for n, e in enumerate(LAZY):
    add(f'L.{n:02d}', e)
for n, e in enumerate(T):
    add(f'T.{n:02d}', e)
for n, e in enumerate(E):
    add(f'E.{n:02d}', e)
# controls: each inner construct alone
for d in (B, N, S, C):
    for k, x in d.items():
        add(f'X.{k}', x if d is not C else f'toJSON({x})')


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = ('v="${!k}"; v="${v//$\'\\r\'/\\\\r}"; v="${v//$\'\\n\'/\\\\n}"; echo "DIFF::$k=[$v]"')


def build():
    fx = os.path.join(ROOT, 'fixtures', NAME)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    lines = [f'name: {NAME}', 'on: push', 'env:'] + [f'  {k}: {yq(v)}' for k, v in WF_ENV.items()]
    lines += ['jobs:', '  vp:', '    strategy:', '      fail-fast: false', '      matrix:',
              '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
              '    env:', '      ec: lower',
              '    defaults:', '      run:', '        shell: bash', '    steps:',
              '      - id: st', '        run: echo "o1=x" >> "$GITHUB_OUTPUT"']
    ids = sorted(cases, key=lambda c: (cases[c][0], c))
    solo = [c for c in ids if cases[c][1] in SOLO]
    rest = [c for c in ids if c not in solo]
    per = 8
    chunks = [rest[i:i + per] for i in range(0, len(rest), per)] + [[c] for c in solo]
    for i, chunk in enumerate(chunks):
        i *= per
        lines += [f'      - name: c{i // per:03d}', '        if: always()', '        continue-on-error: true', '        env:']
        lines += [f'          {cid}: {yq("=${{ " + cases[cid][1] + " }}")}' for cid in chunk]
        lines += ['        run: |', f'          for k in {" ".join(chunk)}; do {PRINT}; done']
    lines += ['      - name: planted red', '        if: always()', '        run: exit 3']
    with open(os.path.join(fx, '.github', 'workflows', 'vp.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write('VP round 1 expression cases. Generated by findings/vp_gen1.py.\n')
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    return len(ids)


if __name__ == '__main__':
    n = build()
    with open(os.path.join(ROOT, 'findings', 'vp_cases1.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print(n, 'cases')
