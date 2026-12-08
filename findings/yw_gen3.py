"""YW generator 3: yw-jif1 (job-level if: forms, YAML literal numbers in env/matrix, step names).

python findings/yw_gen3.py
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx = os.path.join(ROOT, 'fixtures', 'yw-jif1')
shutil.rmtree(fx, ignore_errors=True)
os.makedirs(os.path.join(fx, '.github', 'workflows'))

LIT = ['1.0', '0x10', '1e3', '.5', 'true', 'yes', '~', '010', '1_000', '+1', '0o17', '.inf', '.NaN', '1:30',
       '2001-12-14', '12e03', '1.0e+3', '1.50', '00', '0.0', '-1.0', '1e21', '123456789012345678901',
       'Off', 'NULL', "''", '" 1 "', '1e', '-.5', '+.5']
JIF = ["${{ false }} == true", "'false'", "\"'false'\"", "${{ 'false' }}", "0", "'0'", "\"'0'\"", "' false '",
       "\"${{ false }} \"", "${{ false }}${{ false }}", "success() && 'false'", "fromJSON('false')",
       "\"'0x10' == 16\"", "${{ !cancelled() }}", "vars.NOPE", "github.event_name == 'PUSH'", "|\n      ${{ false }}",
       "${{ 1.0 == '1' }}", "\"'a' < 'B'\"", "${{ null }}", "github.event_name != 'push' || 'x'",
       "contains(github.event_name, 'US')", "\"' ' == 0\"", "${{ github.event.head_commit.message }}x"]
NAMES = ["n ${{ 1.0 }}", "n ${{ 1e21 }}", "n ${{ fromJSON('0.1') }}", "n ${{ null }}|", "n ${{ true }}",
         "n ${{ 'it''s' }}", "n ${{ toJSON(fromJSON('[1]')) }}", "n ${{ format('{0}', 2.50) }}"]

L = ['name: jif', 'on: push', 'env:'] + [f'  L{i:02d}: {v}' for i, v in enumerate(LIT)] + ['jobs:']
L += ['  envlit:', '    runs-on: ${{ matrix.os }}', '    strategy:', '      fail-fast: false', '      matrix:',
      '        os: [ubuntu-latest, windows-latest]', '    steps:', '      - shell: bash', '        env:']
L += [f'          T{i:02d}: ${{{{ toJSON(env.L{i:02d}) }}}}' for i in range(len(LIT))]
L += [f'          E{i:02d}: ${{{{ env.L{i:02d} == 1000 }}}}|${{{{ env.L{i:02d} == 16 }}}}|${{{{ env.L{i:02d} == 1 }}}}'
      for i in range(len(LIT))]
L += ['        run: |',
      f'          for i in $(seq -w 0 {len(LIT) - 1}); do a=L$i; t=T$i; e=E$i; echo "DIFF::EL$i=[${{!a}}]|${{!t}}|${{!e}}"; done']
L += ['  mx:', '    name: mx ${{ matrix.id }} ${{ matrix.os }}', '    runs-on: ${{ matrix.os }}', '    strategy:',
      '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]', '        id: [z]',
      '        exclude:', '          - id: z', '        include:']
for o in ['ubuntu-latest', 'windows-latest']:
    for i, v in enumerate(LIT):
        if v in ("''", '~'):
            continue
        L.append(f'          - {{ os: {o}, id: m{i:02d}, v: {v} }}')
L += ['    steps:', '      - shell: bash', '        env:', '          V: ${{ matrix.v }}', '          T: ${{ toJSON(matrix.v) }}',
      '          E: ${{ matrix.v == 1000 }}|${{ matrix.v == 16 }}|${{ matrix.v == 1 }}',
      '        run: echo "DIFF::MX_${{ matrix.id }}=[$V]|$T|$E"']
for i, f in enumerate(JIF):
    L += [f'  j{i:02d}:', f'    if: {f}', '    runs-on: ${{ matrix.os }}', '    strategy:', '      fail-fast: false',
          '      matrix:', '        os: [ubuntu-latest, windows-latest]', '    steps:',
          f'      - run: echo "DIFF::JIF{i:02d}=ran"', '        shell: bash']
L += ['  names:', '    runs-on: ${{ matrix.os }}', '    strategy:', '      fail-fast: false', '      matrix:',
      '        os: [ubuntu-latest, windows-latest]', '    steps:']
for i, n in enumerate(NAMES):
    L += [f'      - name: {n}', '        shell: bash', f'        run: echo "DIFF::NM{i:02d}=ok"']
with open(os.path.join(fx, '.github', 'workflows', 'jif.yml'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('\n'.join(L) + '\n')
with open(os.path.join(fx, 'README.md'), 'w') as f:
    f.write('YW job-level if forms, YAML literal numbers in env and matrix, step names with expressions.\n')
json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(fx, 'difftest.json'), 'w'))
json.dump({'lit': LIT, 'jif': JIF, 'names': NAMES}, open(os.path.join(ROOT, 'findings', 'yw_cases3.json'), 'w'), indent=0)
print('ok')
