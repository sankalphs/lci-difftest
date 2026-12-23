#!/usr/bin/env python3
"""Generator of the fixtures/pc-* wave 3: job rules around a "Set up job" failure, and two more minimal fixtures."""
from pc_gen2 import *  # noqa: F401,F403
names.clear()
BAD = L3('node99')
ND = f'{R}/nosuch@fx/pc-no-such-branch'
l4 = f'''on: push
jobs:
  jobif:
    if: false
    runs-on: ubuntu-latest
    steps: [{{uses: "{BAD}"}}]
  jobifref:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps: [{{uses: "{ND}"}}]
  coe:
    runs-on: ubuntu-latest
    continue-on-error: true
    outputs: {{o: "x"}}
    steps: [{{run: "echo DIFF::coe.ran=1"}}, {{uses: "{BAD}"}}]
  mtx:
    runs-on: ubuntu-latest
    strategy: {{fail-fast: false, matrix: {{n: [1, 2]}}}}
    outputs: {{o: "x"}}
    steps: [{{run: "echo DIFF::mtx.ran=1"}}, {{if: "matrix.n == 1", uses: "{BAD}"}}]
  dep:
    needs: [coe]
    runs-on: ubuntu-latest
    steps: [{{run: 'echo "DIFF::dep=${{{{ needs.coe.result }}}}/${{{{ needs.coe.outputs.o }}}}"'}}]
  dep2:
    needs: [mtx]
    runs-on: ubuntu-latest
    steps: [{{run: 'echo DIFF::dep2=ran'}}]
  dep3:
    needs: [mtx]
    if: failure()
    runs-on: ubuntu-latest
    steps: [{{run: 'echo "DIFF::dep3=${{{{ needs.mtx.result }}}}/${{{{ needs.mtx.outputs.o }}}}/${{{{ join(needs.*.result) }}}}"'}}]
  shimbad:
    runs-on: ubuntu-latest
    steps: [{{run: "echo DIFF::shimbad.ran=1"}}, {{if: false, uses: "actions/setup-node@pc-no-such-tag"}}, {{if: "always()", run: "echo DIFF::shimbad.always=1"}}]
'''
write('pc-load4', {W + 'l4.yml': l4})
write('pc-min-lknora', {'.lci.yml': '{}\n', 'acts/l/action.yml': SH, W + 'l.yml': wf(job('l', './acts/l', '-', pre=co)), W + 'actions.lock': lock({W + 'l.yml': ['actions/checkout@v4']}, [CO('v4', v417)])})
write('pc-min-nosha', {W + 'n.yml': wf(job('sha', f'{R}/say@' + '0123456789' * 4), job('shaiff', f'{R}/say@' + '0123456789' * 4, tail='        if: false\n'))})
CT = lambda c: b'name: "bell ' + c + b' x"\n' + (HEAD[8:] + '    - {shell: bash, run: "echo DIFF::in=1"}\n').encode()
write('pc-min-ctrl', {W + 'c.yml': wf(job('bell', './acts/bell', '-', pre=co), job('del', './acts/del', '-', pre=co)), 'acts/bell/action.yml': CT(b'\x07'), 'acts/del/action.yml': CT(b'\x7f')})
J2 = lambda j, st: f'''  {j}:
    runs-on: ubuntu-latest
    continue-on-error: true
    steps: [{st}]
  d-{j}:
    needs: [{j}]
    runs-on: ubuntu-latest
    steps: [{{run: 'echo "DIFF::d-{j}=${{{{ needs.{j}.result }}}}"'}}]
'''
write('pc-min-coesetup', {W + 'c.yml': 'on: push\njobs:\n' + J2('setup', f'{{uses: "{BAD}"}}') + J2('noref', f'{{uses: "{R}/say@pc-no-such-branch"}}') + J2('step', '{run: exit 1}')})
print(' '.join(names))
