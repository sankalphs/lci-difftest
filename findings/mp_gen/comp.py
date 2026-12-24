import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
F, S = {}, []


def use(i, path, w='', extra='', outs=''):
    S.append(f'- uses: {path}\n  id: {i}\n  continue-on-error: true\n  env: {{ K: {i} }}\n' + (f'  with: {w}\n' if w else '') + extra + f'- if: always()\n  env: {{ S: "${{{{ toJSON(steps.{i}) }}}}" }}\n  run: echo "DIFF::{i}=$(jq -cS . <<<"$S")"\n')


def comp(n, steps, head=''):
    F[n + '/action.yml'] = f'name: {n}\ndescription: d\n{head}runs:\n  using: composite\n  steps:\n' + '\n'.join('    ' + l for l in steps.strip('\n').split('\n')) + '\n'


W = "sed 's,'\"$GITHUB_WORKSPACE\"',WS,g'"
comp('shells', '''
- run: echo "DIFF::sh.bash=${{ github.action_path }}|$GITHUB_ACTION_PATH||$0" | sed "s,$GITHUB_WORKSPACE,WS,g; s,|[^|]*[.]sh$,|TMP," ; cat "${{ github.action_path }}/data.txt"
  shell: bash
- run: echo "DIFF::sh.sh=${{ github.action_path }}|$GITHUB_ACTION_PATH" | sed "s,$GITHUB_WORKSPACE,WS,g"; cat $GITHUB_ACTION_PATH/data.txt
  shell: sh
- run: |
    import os; print('DIFF::sh.py=' + r'${{ github.action_path }}|'.replace(os.environ['GITHUB_WORKSPACE'], 'WS') + os.environ['GITHUB_ACTION_PATH'].replace(os.environ['GITHUB_WORKSPACE'], 'WS') + open(os.environ['GITHUB_ACTION_PATH'] + '/data.txt').read().strip())
  shell: python
- run: ./tool.sh py
  shell: bash
  working-directory: ${{ github.action_path }}
- run: ./tool.sh rel
  shell: bash
  working-directory: shells
- run: $GITHUB_ACTION_PATH/tool.sh abs; ${{ github.action_path }}/tool.sh abs2; ./shells/tool.sh abs3
  shell: bash
- run: ./noexec.sh
  shell: bash
  working-directory: ./shells/../shells/
- run: echo no shell
'''.replace("- run: echo no shell\n", '- run: |\n    print "DIFF::sh.perl=ok\\n";\n  shell: perl {0}\n'))
F['shells/data.txt'] = 'data\n'
F['shells/tool.sh'] = '#!/bin/bash\necho "DIFF::tool.$1=$0 " | sed "s,$GITHUB_WORKSPACE,WS,g"\n'; F['shells/noexec.sh'] = '#!/bin/bash\necho not reached\n'
use('shells', './shells')
comp('inputs', '''
- id: j
  shell: bash
  env: { I: "${{ toJSON(inputs) }}", A: "${{ inputs.a }}", N: "${{ inputs.nope }}", B: "${{ inputs.flag == true }}|${{ inputs.flag == 'true' }}|${{ inputs.num > 5 }}|${{ inputs['dash-ed'] }}" }
  run: |
    echo "DIFF::$K.in=$(jq -cS . <<<"$I")"; echo "DIFF::$K.b=$B|$A|$N"
    echo "DIFF::$K.envs=$(env | grep -c '^INPUT_')"
    echo "a=${{ inputs.a }}" >> $GITHUB_OUTPUT
- if: inputs.flag
  shell: bash
  run: echo "DIFF::$K.flagif=ran"
- if: inputs.flag == 'true'
  shell: bash
  run: echo "DIFF::$K.flagstr=ran"
- if: ${{ !inputs.req }}
  shell: bash
  run: echo "DIFF::$K.noreq=ran"; exit 0
''', '''inputs:
  a: { default: "${{ github.event_name }}/${{ github.ref_type }}" }
  flag: { default: false, type: boolean }
  num: { default: 10 }
  dash-ed: { default: "${{ github.event_name }}" }
  req: { required: true }
  old: { deprecationMessage: use a, default: o }
outputs:
  a: { value: "${{ steps.j.outputs.a }}" }
  nope: { value: "${{ steps.nope.outputs.x }}" }
  con: { value: "${{ steps.j.conclusion }}-${{ inputs.flag }}" }
  lit: { value: text }
  st: { value: "${{ job.status }}|${{ github.action_status }}|${{ env.K }}|${{ runner.os }}" }
''')
use('in1', './inputs'); use('in2', './inputs', '{ A: x, flag: true, num: 3, old: given, extra: e }'); use('in3', './inputs', "{ a: '', req: false }")
# nested
comp('.', '''
- run: echo "DIFF::root.$K=$GITHUB_ACTION_PATH|${{ github.action_path }}|${{ inputs.depth }}" | sed "s,$GITHUB_WORKSPACE,WS,g"
  shell: bash
- if: inputs.depth == '0'
  uses: ./
  id: self
  with: { depth: '1' }
- if: inputs.depth == '1'
  uses: ./sub/leaf
  id: leaf
- run: echo "DIFF::root.$K.${{ inputs.depth }}.out=${{ steps.self.outputs.o }}|${{ steps.leaf.outputs.o }}|$FROM_LEAF"
  shell: bash
''', 'inputs: { depth: { default: "0" } }\noutputs: { o: { value: "${{ steps.self.outputs.o }}${{ steps.leaf.outputs.o }}+${{ inputs.depth }}" } }\n')
comp('sub/leaf', '''
- id: x
  run: echo "o=leaf" >> $GITHUB_OUTPUT; echo "FROM_LEAF=1" >> $GITHUB_ENV; echo "$GITHUB_ACTION_PATH" >> $GITHUB_PATH; echo "DIFF::leaf=$GITHUB_ACTION_PATH|$GITHUB_ACTION" | sed "s,$GITHUB_WORKSPACE,WS,g"
  shell: bash
- run: leaftool
  shell: bash
''', 'outputs: { o: { value: "${{ steps.x.outputs.o }}" } }\n')
F['sub/leaf/leaftool'] = '#!/bin/sh\necho "DIFF::leaftool=ran"\n'
use('root', './'); use('rootnoslash', './.')
comp('selfrel', '- uses: ./leaf\n'); use('selfrel', './selfrel'); F['selfrel/leaf/action.yml'] = F['sub/leaf/action.yml']
comp('badthen', '- run: echo "DIFF::badthen.first=ran"\n  shell: bash\n- uses: ./none\n- if: always()\n  run: echo "DIFF::badthen.always=ran"\n  shell: bash\n'); use('badthen', './badthen')
comp('badskip', '- run: echo "DIFF::badskip.first=ran"\n  shell: bash\n- if: false\n  uses: ./none\n- run: echo "DIFF::badskip.last=ran"\n  shell: bash\n'); use('badskip', './badskip')
comp('rec', '- uses: ./rec2\n'); comp('rec2', '- run: echo "DIFF::rec2=1"\n  shell: bash\n'); use('rec', './rec')
# outputs of failed step, coe, if
comp('fail', '''
- id: ok
  run: echo "o=1" >> $GITHUB_OUTPUT
  shell: bash
- id: tol
  continue-on-error: true
  run: echo "o=tol" >> $GITHUB_OUTPUT; exit 4
  shell: bash
- if: steps.tol.outcome == 'failure'
  run: echo "DIFF::fail.tol=${{ steps.tol.outcome }}|${{ steps.tol.conclusion }}|${{ steps.tol.outputs.o }}|${{ job.status }}|${{ github.action_status }}"
  shell: bash
- id: bad
  continue-on-error: ${{ inputs.coe == 'true' }}
  run: echo "o=bad" >> $GITHUB_OUTPUT; echo "x y" >> $GITHUB_STEP_SUMMARY; exit 5
  shell: bash
- run: echo "DIFF::fail.$K.next=ran"
  shell: bash
- if: failure()
  id: f
  run: echo "DIFF::fail.$K.onfail=${{ steps.bad.outcome }}|${{ job.status }}|${{ github.action_status }}"; echo "o=f" >> $GITHUB_OUTPUT
  shell: bash
- if: always() && steps.bad.outputs.o == 'bad'
  run: echo "DIFF::fail.$K.always=ran"; exit 6
  shell: bash
- if: ${{ failure() || cancelled() }}
  run: echo "DIFF::fail.$K.last=ran"
  shell: bash
''', 'inputs: { coe: { default: "false" } }\noutputs:\n  ok: { value: "${{ steps.ok.outputs.o }}" }\n  bad: { value: "${{ steps.bad.outputs.o }}-${{ steps.bad.outcome }}-${{ steps.bad.conclusion }}" }\n  f: { value: "${{ steps.f.outputs.o || \'none\' }}" }\n')
use('fail', './fail'); use('failcoe', './fail', '{ coe: true }')
comp('timeout', '- run: sleep 1\n  shell: bash\n  - if: always()\n  run: echo "DIFF::timeout.after=ran"\n  shell: bash\n'); use('timeout', './timeout')
comp('empty', '[]'); F['empty/action.yml'] = 'name: e\nruns: { using: composite, steps: [] }\n'; use('empty', './empty')
comp('names', '- name: "say ${{ inputs.x }}"\n  run: echo hi\n  shell: bash\n- name: ""\n  run: echo hi2\n  shell: bash\n- run: |\n\n    echo multi\n    echo line\n  shell: bash\n', 'inputs: { x: { default: X } }\n'); use('names', './names')
comp('defs', '- run: pwd | sed "s,$GITHUB_WORKSPACE,WS,;s,^,DIFF::defs.pwd=,"; echo "DIFF::defs.env=$WFENV|$JOBENV|$K|${{ env.WFENV }}|${{ matrix.v }}|${{ strategy.job-total }}"\n  shell: bash\n', 'defaults: { run: { working-directory: sub } }\n'); 
comp('defs2', F['defs/action.yml'].split('  steps:\n')[1].replace('\n    ', '\n').replace('    -', '-', 1).replace('defs.', 'defs2.')); use('defs2', './defs2'); use('defs', './defs')
comp('setout', '- run: echo "::set-output name=v::old style"; echo "::save-state name=s::1"\n  id: a\n  shell: bash\n', 'outputs: { v: { value: "${{ steps.a.outputs.v }}" }, all: { value: "${{ toJSON(steps.a.outputs) }}" }, stepsall: { value: "${{ join(steps.*.outcome) }}" } }\n'); use('setout', './setout')
comp('checkout', '- uses: actions/checkout@v5\n  with: { clean: false }\n- uses: actions/setup-node@v4\n  id: n\n  with: { node-version: 22 }\n- run: node -p "\'DIFF::node=\' + process.version.split(\'.\')[0]"\n  shell: bash\n'); use('checkout', './checkout')
n = 14
J = {}
for i in range(0, len(S), n):
    J[f'j{i // n}'] = 'env: { JOBENV: je }\ndefaults: { run: { shell: bash } }\nstrategy: { matrix: { v: [mv] } }\nsteps:\n' + '\n'.join('  ' + l for l in ('- uses: actions/checkout@v5\n' + ''.join(S[i:i + n])).strip().split('\n'))
F['.github/workflows/ci.yml'] = wf('ci', J, 'on: push\nenv: { WFENV: we }')
if __name__ == '__main__':
    write('mp-comp2', F, {'lci_args': ['--isolate'], 'exec': ['shells/tool.sh', 'sub/leaf/leaftool']})
