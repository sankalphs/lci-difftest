#!/usr/bin/env python3
"""VR stepsCancelled fixture: a job timeout cancels step st; if: always() steps read it in many forms.

  python findings/vr_cancel.py [name]

Writes fixtures/<name> (default vr-cancel2; fixtures/vr-cancel is the first, refused version) and findings/vr_cases_cancel.json.
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'vr-cancel2'

C = [
    "steps.st.outcome", "steps.st.conclusion", "steps['st'].outcome", "(steps).st.outcome", "steps.ST.outcome",
    "steps[format('{0}', 'st')].outcome", "steps[env.KSID].outcome", "contains(steps.*.outcome, 'cancelled')",
    "contains(steps.*.conclusion, 'cancelled')", "join(steps.*.outcome, ',')", "steps.st.outputs.o1",
    "steps[format('{0}', 'st')].outputs.o1", "steps.st == steps['st']", "steps.st == steps.st",
    "steps.st.outcome == steps[format('{0}', 'st')].outcome", "fromJSON('[10,20]')[steps.st.outcome == 'cancelled']",
    "steps.st && 'Y' || 'N'", "fromJSON('[10,20]')[!!steps.st]", "toJSON(steps.st.outputs)", "steps['st']['outcome']",
    "steps.st['outcome']", "job.status", "steps.ok.outcome", "format('{0}', steps.st.outcome)",
    "steps.st.outcome < 'd'", "fromJSON('[10,20]')[steps[format('{0}', 'st')].outcome == 'cancelled']",
    "toJSON(steps.*.outcome)", "steps[env.KSID].conclusion", "steps[format('{0}', 'ST')].outcome",
    "steps.*.outcome[1]", "steps.st.outcome == 'CANCELLED'", "(steps.st.outcome && 'a') < '_'",
    "fromJSON('[10,20]')[(steps.st.outcome == 'cancelled') && 1.5 || 0.5]", "steps.st.outputs['O1']",
    "toJSON(steps.st.outputs.*)", "contains(steps.*.outputs.o1, 'x')", "steps.nosuch.outcome == null",
    "steps[format('{0}', 'ok')].outcome",
]
GATES = [
    ('g0', "always() && steps.st.outcome == 'cancelled'"),
    ('g1', "always() && steps[format('{0}', 'st')].outcome == 'cancelled'"),
    ('g2', "always() && contains(steps.*.outcome, 'cancelled')"),
    ('g3', "always() && steps[env.KSID].conclusion == 'cancelled'"),
    ('n1', "always() && steps[format('{0}', 'st')].outcome == 'success'"),
]
ACT = ["job.status", "job['status']", "job[format('{0}', 'status')]", "contains(job.*, 'cancelled')",
       "github.action_status", "job.status == 'CANCELLED'"]


def yq(s):
    return json.dumps(s, ensure_ascii=True)


PRINT = 'for k in {keys}; do v="${{!k}}"; v="${{v//$\'\\n\'/\\\\n}}"; echo "DIFF::{p}$k=[$v]"; done'


def main():
    cases = {f'C{i:02d}': ['C', e] for i, e in enumerate(C)}
    acts = {f'A{i:02d}': ['A', e] for i, e in enumerate(ACT)}
    fx = os.path.join(ROOT, 'fixtures', NAME)
    shutil.rmtree(fx, ignore_errors=True)
    os.makedirs(os.path.join(fx, '.github', 'workflows'))
    os.makedirs(os.path.join(fx, '.github', 'actions', 'vr'))
    L = [f'name: {NAME}', 'on: push', 'env:', '  KSID: st', 'jobs:',
         '  vr:', '    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
         '    runs-on: ${{ matrix.os }}', '    timeout-minutes: 1', '    defaults:', '      run:', '        shell: bash',
         '    steps:', '      - uses: actions/checkout@v4', '      - id: ok', '        run: echo "DIFF::ok=ran"',
         '      - id: st', '        run: |', '          echo "o1=x" >> "$GITHUB_OUTPUT"', '          sleep 100',
         '          echo "DIFF::st=finished"']
    ids = list(cases)
    for c in range(0, len(ids), 20):
        chunk = ids[c:c + 20]
        L += [f'      - name: values {c // 20}', '        if: always()', '        env:']
        L += [f'          {k}: {yq("=${{ " + cases[k][1] + " }}")}' for k in chunk]
        L += ['        run: ' + yq(PRINT.format(keys=' '.join(chunk), p=''))]
    for k, e in GATES:
        L += [f'      - name: gate {k}', f'        if: {yq(e)}', f'        run: echo "DIFF::if.{k}=ran"']
    L += ['      - name: composite', '        if: always()', '        uses: ./.github/actions/vr', '        with:']
    L += [f'          {k.lower()}: {yq("=${{ " + cases[k][1] + " }}")}' for k in ids]
    with open(os.path.join(fx, '.github', 'workflows', 'vr.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')
    A = ['name: vr', 'description: vr cases', 'inputs:']
    for k in ids:
        A += [f'  {k.lower()}:', '    description: case', '    required: false']
    A += ['runs:', '  using: composite', '  steps:']
    for c in range(0, len(ids), 30):
        chunk = ids[c:c + 30]
        A += ['    - shell: bash', '      env:']
        A += [f'        W{k}: ${{{{ inputs.{k.lower()} }}}}' for k in chunk]
        A += ['      run: ' + yq(PRINT.format(keys=' '.join('W' + k for k in chunk), p=''))]
    A += ['    - shell: bash', '      env:']
    A += [f'        {k}: {yq("=${{ " + acts[k][1] + " }}")}' for k in acts]
    A += ['      run: ' + yq(PRINT.format(keys=' '.join(acts), p='act.'))]
    with open(os.path.join(fx, '.github', 'actions', 'vr', 'action.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(A) + '\n')
    with open(os.path.join(fx, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    with open(os.path.join(fx, 'README.md'), 'w', newline='\n') as f:
        f.write('VR stepsCancelled fixture. Generated by findings/vr_cancel.py.\n')
    allc = dict(cases)
    allc.update({'act.' + k: v for k, v in acts.items()})
    allc.update({'W' + k: ['C-with', cases[k][1]] for k in ids})
    with open(os.path.join(ROOT, 'findings', 'vr_cases_cancel.json'), 'w', encoding='utf-8') as f:
        json.dump(allc, f, indent=0)
    print(NAME, len(cases))


if __name__ == '__main__':
    main()
