"""Generates .github/workflows/io.yml. Run from this folder: python gen.py"""
IO = ['fstat', 'bigexit', 'bigerr', 'bigexit3', 'partial', 'partialexit', 'exit257', 'exitneg2',
      'exit65536', 'exitcode512', 'exitstr', 'kill']
TLA = ['ok', 'never', 'reject', 'exitcode']

lines = ['name: io', 'on: push', 'jobs:', '  io:',
         "    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }",
         '    runs-on: ${{ matrix.os }}', '    steps:', '      - uses: actions/checkout@v4']
rep = []
for m in IO:
    lines += [f'      - id: io_{m}', '        continue-on-error: true', '        uses: ./.github/actions/io',
              f'        with: {{ mode: {m} }}']
    rep.append(f'echo "DIFF::{m}.outcome=${{{{ steps.io_{m}.outcome }}}} tail=${{{{ steps.io_{m}.outputs.tail }}}} before=${{{{ steps.io_{m}.outputs.before }}}}"')
for m in TLA:
    lines += [f'      - id: tla_{m}', '        continue-on-error: true', '        uses: ./.github/actions/tla',
              f'        with: {{ mode: {m} }}']
    rep.append(f'echo "DIFF::tla_{m}.outcome=${{{{ steps.tla_{m}.outcome }}}} r=${{{{ steps.tla_{m}.outputs.r }}}}"')
lines += ['      - if: always()', '        shell: bash', '        run: |']
lines += ['          ' + r for r in rep]
with open('.github/workflows/io.yml', 'w', newline='\n') as f:
    f.write('\n'.join(lines) + '\n')
