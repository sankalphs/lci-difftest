#!/usr/bin/env python3
"""VO round 3: indexes and .* receivers that hold another part lci rewrites (float/string/bool index,
fromJSON text fixes, object compares), so the outer rewrite evaluates them with plain act first.

  python findings/vo_gen3.py [fixture-name]

Writes fixtures/<name> and findings/vo_cases3.json. Same marker format as vo_gen.py.
Also one step whose whole env: values are an array / object (no '=' prefix), with continue-on-error.
"""
import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'vo-gen3'
WF_ENV = {'E1': '1', 'E15': '1.5', 'EZ': '0', 'EJA': '[[1,2],[3,4]]'}

# Inner parts: (text, kind) - an index value, or a collection receiver.
IDX_IN = [  # each gives 1 on GitHub (or a value whose floor is 1)
    "fromJSON('[0,1]')[1.5]", "fromJSON('[0,1]')['1']", "fromJSON('[0,1]')[env.E1]", "fromJSON('[0,1]')[true]",
    "fromJSON('{\"1\":1}')[1]", "fromJSON('{\"true\":1}')[true]", "fromJSON('{\"1.5\":1}')[1.5]",
    "fromJSON('[0,1]')[env.E15]", "fromJSON('[0.5,1.5]')[1]", "fromJSON('[0,1]')[fromJSON('[0,1]')[1.5]]",
    "fromJSON('[\"0\",\"1\"]')[1.5]", "fromJSON('[\"0\",\"1.5\"]')[1]", "fromJSON(1)", "fromJSON('1,')",
    "fromJSON('[0,1,]')[1]", "fromJSON('{\"a\":0,\"A\":1}').a", "fromJSON('[{\"a\":1}]')[0.5].a",
    "fromJSON('[[0,1]]')[0][1.5]", "fromJSON('[0,1]')[' 1 ']", "fromJSON('[0,1]')['0x1']",
    "fromJSON('[0,1]')[null] && 1 || 1",
]
OUTER_IDX = ["fromJSON('[10,20,30]')[{i}]", "fromJSON('{{\"1\":\"one\",\"0\":\"zero\"}}')[{i}]",
             "toJSON(fromJSON('[[5],[6,7]]')[{i}].*)", "fromJSON('[10,20,30]')[{i}] == 20", "{i}",
             "toJSON({i})", "fromJSON(env.EJA)[{i}][{i}]"]

REC_IN = [  # receivers (collections)
    "fromJSON('[[1,2],[3,4]]')[1.5]", "fromJSON('[[1,2],[3,4]]')['1']", "fromJSON('[[1,2],[3,4]]')[env.E1]",
    "fromJSON('[[1,2],[3,4]]')[true]", "fromJSON('{\"1\":[3,4]}')[1]", "fromJSON('{\"true\":[3,4]}')[true]",
    "fromJSON('[[1,2],[3,4],]')[1]", "fromJSON('{\"a\":[1,2],\"A\":[3,4]}').a", "fromJSON(env.EJA)[env.E15]",
    "fromJSON('[{\"y\":[1,2]},{\"y\":[3,4]}]')[1.5].y", "fromJSON('[{\"y\":[1,2]},{\"y\":[3,4]}]')['1'].y",
    "(fromJSON('[1]') == fromJSON('[1]') && fromJSON('[1,2]') || fromJSON('[3,4]'))",
    "(fromJSON('{}') != fromJSON('{}') && fromJSON('[1,2]') || fromJSON('[3,4]'))",
    "fromJSON(format('[{0},{1}]', 3, 4))", "fromJSON(toJSON(fromJSON('[3,4]')))",
    "fromJSON('[[1,2],[3,4]]')[fromJSON('[0,1]')[1.5]]",
]
OUTER_REC = ["toJSON({r}.*)", "join({r}.*, '-')", "contains({r}.*, 3)", "join({r}, '-')", "toJSON({r})",
             "contains({r}, 3)", "{r}[1]", "{r}[0.5]", "{r}['1']", "toJSON(fromJSON(format('[{{0}}]', toJSON({r}))).*.*)"]

cases = {}


def add(group, expr):
    cid = 'V' + hashlib.sha1(expr.encode()).hexdigest()[:7].upper()
    cases.setdefault(cid, [group, expr])


for n, i in enumerate(IDX_IN):
    for o in OUTER_IDX:
        add(f'i{n:02d}', o.format(i=i))
for n, r in enumerate(REC_IN):
    for o in OUTER_REC:
        add(f'r{n:02d}', o.format(r=r))


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = ('v="${!k}"; v="${v//$\'\\r\'/\\\\r}"; v="${v//$\'\\n\'/\\\\n}"; echo "DIFF::$k=[$v]"')


def build():
    fx = os.path.join(ROOT, 'fixtures', NAME)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    lines = [f'name: {NAME}', 'on: push', 'env:'] + [f'  {k}: {yq(v)}' for k, v in WF_ENV.items()]
    lines += ['jobs:', '  vo:', '    strategy:', '      fail-fast: false', '      matrix:',
              '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
              '    defaults:', '      run:', '        shell: bash', '    steps:']
    ids = sorted(cases, key=lambda c: (cases[c][0], c))
    per = 20
    for i in range(0, len(ids), per):
        chunk = ids[i:i + per]
        lines += [f'      - name: c{i // per:03d}', '        if: always()', '        continue-on-error: true', '        env:']
        lines += [f'          {cid}: {yq("=${{ " + cases[cid][1] + " }}")}' for cid in chunk]
        lines += ['        run: |', f'          for k in {" ".join(chunk)}; do {PRINT}; done']
    for n, e in (('W1', "fromJSON('[1,2]')"), ('W2', "fromJSON('{\"a\":1}')"), ('W3', "fromJSON('[]')")):
        lines += [f'      - name: whole {n}', '        id: ' + n.lower(), '        if: always()',
                  '        continue-on-error: true', '        env:', f'          {n}: {yq("${{ " + e + " }}")}',
                  f'        run: echo "DIFF::{n}=[${n}]"']
    lines += ['      - name: whole outcomes', '        if: always()', '        run: |',
              '          echo "DIFF::W.o=${{ steps.w1.outcome }},${{ steps.w2.outcome }},${{ steps.w3.outcome }}"',
              '      - name: planted red', '        if: always()', '        run: exit 3']
    with open(os.path.join(fx, '.github', 'workflows', 'vo.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write('VO round 3 expression cases. Generated by findings/vo_gen3.py.\n')
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    return len(ids)


if __name__ == '__main__':
    n = build()
    with open(os.path.join(ROOT, 'findings', 'vo_cases3.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, ensure_ascii=False, indent=0)
    print(n, 'cases')
