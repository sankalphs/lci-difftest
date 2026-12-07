"""Generate fixtures/xy-stream/.github/workflows/stream.yml from cases.py."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'xy-stream')
src = open(os.path.join(FX, 'cases.py'), encoding='utf-8').read()
cases = re.findall(r"^    '([a-z0-9_]+)': lambda", src, re.M)

out = ['name: xy-stream', 'on: push', 'jobs:', '  stream:',
       '    strategy:', '      fail-fast: false', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
       '    runs-on: ${{ matrix.os }}', '    timeout-minutes: 10',
       '    defaults:', '      run:', '        shell: bash', '    steps:',
       '      - uses: actions/checkout@v4']
for c in cases:
    out += [f'      - id: {c}', f'        run: python cases.py {c}']
out += ['      - name: report', '        env:']
for c in cases:
    out.append(f'          E_{c}: ${{{{ steps.{c}.outputs.v }}}}')
out += ['        run: |', "          h() { printf '%s' \"$1\" | od -An -tx1 | tr -d ' \\n'; }"]
for c in cases:
    out.append(f"          echo \"DIFF::{c}.s=$(h '${{{{ steps.{c}.outputs.v }}}}')\"")
    out.append(f"          echo \"DIFF::{c}.e=$(h \"$E_{c}\")\"")
out.append("          echo \"DIFF::bad8_name.json=$(h '${{ toJSON(steps.bad8_name.outputs) }}')\"")
out += ['  planted:', '    strategy:', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
        '    runs-on: ${{ matrix.os }}', '    steps:',
        '      - run: echo "DIFF::planted.ran=yes"; exit 3', '        shell: bash']
d = os.path.join(FX, '.github', 'workflows')
os.makedirs(d, exist_ok=True)
open(os.path.join(d, 'stream.yml'), 'w', newline='\n').write('\n'.join(out) + '\n')
print(len(cases), 'cases')
