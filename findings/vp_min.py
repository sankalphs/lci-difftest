#!/usr/bin/env python3
"""VP minimal fixtures: one per finding. Each puts the cases in step env:, step if: gates, job if: marker jobs,
with: of a local composite action, and env:/if: inside that action.

  python findings/vp_min.py [suffix]

Writes fixtures/vp-min-opkind<suffix>, vp-min-lazy<suffix>, vp-min-struct<suffix>.
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUF = sys.argv[1] if len(sys.argv) > 1 else ''

FX = {
    'opkind': {
        'env': [
            ('K0', "fromJSON('[3,4]')[1]"),                                                        # control 4
            ('KC', "'_' < 'a'"),                                                                    # control false
            ('K1', "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1]"),
            ('K2', "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))['1']"),
            ('K3', "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[env.E1]"),
            ('K4', "('_' < 'a' && fromJSON('{\"true\":\"o\"}') || fromJSON('[3,4]'))[true]"),
            ('K5', "('+1' == 1 && fromJSON('{\"1.5\":\"o\"}') || fromJSON('[3,4]'))[1.5]"),
            ('K6', "(null != null && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1]"),
        ],
        'if': [
            ('g0', "fromJSON('[3,4]')[1] == 4"),
            ('g1', "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1] == 4"),
            ('g2', "('+1' == 1 && fromJSON('{\"1.5\":true}') || fromJSON('[false,false]'))[1.5]"),
        ],
        'act_env': [('A1', "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1]")],
        'act_if': "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1] == 4",
    },
    'lazy': {
        'env': [
            ('L0', "fromJSON('[10,20]')[true || false]"),                                         # control 20
            ('L1', "fromJSON('[10,20]')[true || format('{', 1)]"),
            ('L2', "fromJSON('[10,20]')[(true || format('{', 1)) && 1.5]"),
            ('L3', "fromJSON('{\"1.5\":\"o\"}')[(true || format('{', 1)) && 1.5]"),
            ('L4', "fromJSON('[10,20]')[(true || format('{0:x}', 1)) && 1.5]"),
            ('L5', "((true || format('{', 1)) && fromJSON('[[1,2],[3,4]]'))[true][0]"),
            ('L6', "((true || format('{', 1)) && 'a') > '_'"),
            ('L7', "((true || false) && 'a') > '_'"),                                              # control false
        ],
        'if': [
            ('g0', "fromJSON('[false,true]')[true || false]"),
            ('g1', "fromJSON('[false,true]')[true || format('{', 1)]"),
            ('g2', "fromJSON('[false,true]')[(true || format('{', 1)) && 1.5]"),
        ],
        'act_env': [('A1', "fromJSON('[10,20]')[true || format('{', 1)]")],
        'act_if': "fromJSON('[false,true]')[true || format('{', 1)]",
    },
    'struct': {
        'env': [
            ('S0', "steps.st && 'Y' || 'N'"),                                                       # control Y
            ('S1', "fromJSON('[10,20]')[!!steps.st]"),
            ('S2', "fromJSON('[10,20]')[!steps.st]"),
            ('S3', "(steps.st && 'a') == 'A'"),
            ('S4', "(job && '+1') == 1"),
            ('S5', "(job && fromJSON('[10,20]') || fromJSON('{\"1\":\"o\"}'))[env.E1]"),
            ('S6', "toJSON((job && fromJSON('[[1,2]]') || fromJSON('[[3,4]]')).*)"),
            ('S7', "(steps).st && 'Y' || 'N'"),
            ('S8', "(steps)['st'] && 'Y' || 'N'"),
            ('S9', "toJSON(fromJSON('[[10,20],[30,40]]').*[steps.st && 1 || 0])"),
        ],
        'if': [
            ('g0', "steps.st && true"),
            ('g1', "fromJSON('[false,true]')[!!steps.st]"),
            ('g2', "(steps).st && true"),
            ('g3', "(job && 'a') == 'A'"),
        ],
        'act_env': [('A1', "fromJSON('[10,20]')[!!job]"), ('A2', "(job) && 'Y' || 'N'")],
        'act_if': "fromJSON('[false,true]')[!!job]",
    },
}
JOB_IF = {
    'opkind': [('j0', "fromJSON('[3,4]')[1] == 4"),
               ('j1', "('_' < 'a' && fromJSON('{\"1\":\"o\"}') || fromJSON('[3,4]'))[1] == 4")],
    'lazy': [('j0', "fromJSON('[false,true]')[true || false]"),
             ('j1', "fromJSON('[false,true]')[true || format('{', 1)]")],
    'struct': [('j0', "needs.up && true"), ('j1', "fromJSON('[false,true]')[!!needs.up]"),
               ('j2', "(needs).up && true")],
}


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = 'for k in {keys}; do v="${{!k}}"; v="${{v//$\'\\n\'/\\\\n}}"; echo "DIFF::{p}$k=[$v]"; done'


def build(kind, spec):
    name = f'vp-min-{kind}{SUF}'
    fx = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    os.makedirs(os.path.join(fx, '.github', 'actions', 'vp'))
    mat = ['    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
           '    runs-on: ${{ matrix.os }}', '    defaults:', '      run:', '        shell: bash']
    L = [f'name: {name}', 'on: push', 'env:', '  E1: "1"', 'jobs:', '  up:'] + mat + \
        ['    steps:', '      - run: echo "DIFF::up=ran"', '  vp:'] + mat + ['    steps:', '      - uses: actions/checkout@v4',
         '      - id: st', '        run: echo "o1=x" >> "$GITHUB_OUTPUT"',
         '      - name: values', '        env:']
    L += [f'          {k}: {yq("=${{ " + e + " }}")}' for k, e in spec['env']]
    L += ['        run: ' + yq(PRINT.format(keys=' '.join(k for k, _ in spec['env']), p=''))]
    for k, e in spec['if']:
        L += [f'      - name: gate {k}', f'        if: {yq(e)}', f'        run: echo "DIFF::if.{k}=ran"']
    L += ['      - name: composite', '        uses: ./.github/actions/vp', '        with:']
    L += [f'          {k.lower()}: {yq("=${{ " + e + " }}")}' for k, e in spec['env']]
    for k, e in JOB_IF[kind]:
        L += [f'  if-{k}:', '    needs: up', f'    if: {yq(e)}'] + mat + \
             ['    steps:', f'      - run: echo "DIFF::job.{k}=ran"']
    L += ['  planted-red:', '    runs-on: ubuntu-latest', '    steps:', '      - run: exit 3']
    with open(os.path.join(fx, '.github', 'workflows', 'vp.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    A = ['name: vp', 'description: vp cases', 'inputs:']
    for k, _ in spec['env']:
        A += [f'  {k.lower()}:', '    description: case', '    required: false']
    A += ['runs:', '  using: composite', '  steps:', '    - shell: bash', '      env:']
    A += [f'        W{k}: ${{{{ inputs.{k.lower()} }}}}' for k, _ in spec['env']]
    A += ['      run: ' + yq(PRINT.format(keys=' '.join('W' + k for k, _ in spec['env']), p=''))]
    A += ['    - shell: bash', '      env:']
    A += [f'        {k}: {yq("=${{ " + e + " }}")}' for k, e in spec['act_env']]
    A += ['      run: ' + yq(PRINT.format(keys=' '.join(k for k, _ in spec['act_env']), p='act.'))]
    A += ['    - shell: bash', f'      if: {yq(spec["act_if"])}', '      run: echo "DIFF::act.if=ran"']
    with open(os.path.join(fx, '.github', 'actions', 'vp', 'action.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(A) + '\n')
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write(f'VP minimal fixture ({kind}). Generated by findings/vp_min.py.\n')
    return name


if __name__ == '__main__':
    print(' '.join(build(k, s) for k, s in FX.items()))
