"""YW generator 4: yw-comp1 (if: forms and raw values inside local composite actions).

python findings/yw_gen4.py
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx = os.path.join(ROOT, 'fixtures', 'yw-comp1')
shutil.rmtree(fx, ignore_errors=True)
cases = json.load(open(os.path.join(ROOT, 'findings', 'yw_cases.json'), encoding='utf-8'))


def w(rel, text):
    p = os.path.join(fx, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


IFS = ["'false'", "\"'false'\"", "${{ 'false' }}", "${{ false }} == true", "${{ false }}", "0", "'0'", "\"'0'\"",
       "' false '", "\"${{ false }} \"", "${{ false }}${{ false }}", "success() && 'false'", "fromJSON('false')",
       "true && 'x'", "\"'0x10' == 16\"", "${{ !cancelled() }}", "${{ !'0' }}", "${{ success() }} && false",
       "'success() || true'", "always() && false", "${{ 0 }}", "${{ null }}", "${{ fromJSON('[]') }}",
       "${{ 'true' == true }}", "${{ false || '' }}", "|\n        ${{ false }}", "${{ 1.0 == '1' }}",
       "${{ 'null' }}", "${{ '0' }}", "${{ 'success()' }}", "${{ fromJSON('0') }}", "env.F", "env.Z", "${{ env.F }}",
       "inputs.f", "${{ inputs.f }}", "inputs.f == 'false'", "${{ inputs.z }}", "\"${{ inputs.f }}\"",
       "github.action_path != ''", "\"'FALSE' == 'false'\""]
# forms lci refuses in a workflow file: one action each
SOLO = ["${{ 'x' }}", "' '", "${{ '' }}", "${{ ' ' }}", "'FALSE'", "${{ 'False' }}", "${{ 'abc def' }}", "''",
        "${{ 'a.b' }}"]
IFF = ["true", "${{ true }}", "failure() || true", "${{ failure() }} == 'x'", "${{ cancelled() || true }}",
       "'true'", "\"'x'\"", "${{ 'x' }}", "${{ true }} && true", "${{ !success() }}", "success() == false",
       "${{ success() }}", "failure() && 'x'", "${{ always() }}", "\"${{ always() }} \"",
       "${{ format('{0}', failure()) }}", "format('{0}', failure()) == 'true'", "!cancelled()".join(['"', '"']),
       "${{ 1 }}", "${{ steps.f.outcome }} == 'failure'", "steps.f.outcome == 'failure'", "job.status == 'failure'"]


def act_ifs(name, forms, prefix, fail_first=False):
    L = ['name: ' + name, 'inputs:', '  f: {default: "false"}', '  z: {default: "0"}', 'runs:', '  using: composite',
         '  steps:']
    if fail_first:
        L += ['    - id: f', '      shell: bash', '      run: exit 3']
    for i, f in enumerate(forms):
        L += [f'    - id: c{i:02d}', f'      if: {f}', '      shell: bash', f'      run: echo "DIFF::{prefix}{i:02d}=ran"']
    L += ['    - if: always()', '      shell: bash', '      run: |']
    L += [f'        echo "DIFF::{prefix}{i:02d}.o=${{{{ steps.c{i:02d}.outcome }}}}"' for i in range(len(forms))]
    return '\n'.join(L) + '\n'


w('.github/actions/ci/action.yml', act_ifs('ci', IFS, 'CI'))
w('.github/actions/cf/action.yml', act_ifs('cf', IFF, 'CF', fail_first=True))
for i, f in enumerate(SOLO):
    w(f'.github/actions/s{i:02d}/action.yml', act_ifs(f's{i:02d}', [f], f'CS{i:02d}_'))

# raw values inside a composite env
ids = [k for k, (g, kind, e) in cases.items() if g in ('raw', 'numstr', 'not', 'andor3', 'evalstr', 'nullcmp')]
PRINT = 'v="${!k}"; v="${v//$\'\\r\'/\\\\r}"; v="${v//$\'\\n\'/\\\\n}"; echo "DIFF::$k=[$v]"'
L = ['name: cv', 'runs:', '  using: composite', '  steps:']
for c in range(0, len(ids), 40):
    chunk = ids[c:c + 40]
    L += ['    - shell: bash', '      env:']
    L += [f'        {k}: {json.dumps("${{ " + cases[k][2] + " }}", ensure_ascii=False)}' for k in chunk]
    L += ['      run: |', f'        for k in {" ".join(chunk)}; do {PRINT}; done']
w('.github/actions/cv/action.yml', '\n'.join(L) + '\n')

steps = ['      - uses: actions/checkout@v4', '      - uses: ./.github/actions/ci', '      - uses: ./.github/actions/cv',
         '      - uses: ./.github/actions/cf', '        continue-on-error: true']
for i in range(len(SOLO)):
    steps += [f'      - uses: ./.github/actions/s{i:02d}', '        continue-on-error: true']
wf = f'''name: comp
on: push
env:
  F: false
  Z: "0"
  NUM: "5"
jobs:
  comp:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
{chr(10).join(steps)}
      - if: always()
        shell: bash
        run: echo "DIFF::END=${{{{ job.status }}}}"
'''
w('.github/workflows/comp.yml', wf)
w('README.md', 'YW if: forms and raw values inside local composite actions.\n')
w('difftest.json', json.dumps({'lci_args': ['--parallel', '1']}))
json.dump({'ifs': IFS, 'solo': SOLO, 'iff': IFF}, open(os.path.join(ROOT, 'findings', 'yw_cases4.json'), 'w'), indent=0)
print(len(ids), 'value cases')
