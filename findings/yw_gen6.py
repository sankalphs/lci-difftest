"""YW: writes fixtures/yw-min-compif (composite if: whitespace around ${{ }}, empty forms, load-time bad if)."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'yw-min-compif')

def action(name, steps):
    d = os.path.join(FX, '.github', 'actions', name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'action.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('name: %s\nruns:\n  using: composite\n  steps:\n' % name)
        for s in steps:
            f.write(s)

def st(sid, cond, key):
    return '    - id: %s\n      if: %s\n      shell: bash\n      run: echo "DIFF::%s=ran"\n' % (sid, cond, key)

def outs(keys):
    return ('    - if: always()\n      shell: bash\n      run: |\n' +
            ''.join('        echo "DIFF::%s.o=${{ steps.%s.outcome }}"\n' % (k, s) for s, k in keys))

# whitespace around a whole ${{ }} in a composite step if:
ws = [('a', '"${{ false }} "', 'ws_trail'), ('b', '" ${{ false }}"', 'ws_lead'),
      ('c', '|\n        ${{ false }}', 'ws_block'), ('d', '>-\n        ${{ false }}', 'ws_folded'),
      ('e', '"${{ true }} "', 'ws_true'), ('f', '"${{ failure() }} "', 'ws_failure'),
      ('g', '" false "', 'ws_plain')]
action('ws', [st(s, c, k) for s, c, k in ws] + [outs([(s, k) for s, _, k in ws])])

# same forms at workflow level (control)
# empty if: forms, one composite each
em = [('em1', "''"), ('em2', "' '"), ('em3', "${{ '' }}"), ('em4', "${{ ' ' }}")]
for n, c in em:
    action(n, [st('a', c, n), outs([('a', n)])])

# load-time bad if: steps before and after it
action('bad', ['    - shell: bash\n      run: echo "DIFF::bad_before=ran"\n',
               st('x', "${{ 'x' }}", 'bad_x'),
               '    - if: always()\n      shell: bash\n      run: echo "DIFF::bad_always=ran"\n'])
action('bad2', ['    - shell: bash\n      run: echo "DIFF::bad2_before=ran"\n',
                st('x', 'nope.x', 'bad2_x'),
                '    - if: always()\n      shell: bash\n      run: echo "DIFF::bad2_always=ran"\n'])

wf = '''name: compif
on: push
jobs:
  compif:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - id: ws
        uses: ./.github/actions/ws
'''
for n, _ in em:
    wf += '      - id: %s\n        continue-on-error: true\n        uses: ./.github/actions/%s\n' % (n, n)
wf += '''      - id: bad
        continue-on-error: true
        uses: ./.github/actions/bad
      - id: bad2
        continue-on-error: true
        uses: ./.github/actions/bad2
      - id: wtrail
        if: "${{ false }} "
        shell: bash
        run: echo "DIFF::wf_trail=ran"
      - if: always()
        shell: bash
        run: |
'''
for n in ['ws'] + [n for n, _ in em] + ['bad', 'bad2']:
    wf += '          echo "DIFF::step_%s=${{ steps.%s.outcome }}/${{ steps.%s.conclusion }}"\n' % (n, n, n)
wf += '          echo "DIFF::END=${{ job.status }}"\n'
wf += '''  green:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: echo "DIFF::green=ok"
'''
os.makedirs(os.path.join(FX, '.github', 'workflows'), exist_ok=True)
with open(os.path.join(FX, '.github', 'workflows', 'compif.yml'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(wf)
with open(os.path.join(FX, 'README.md'), 'w', encoding='utf-8') as f:
    f.write('YW minimal: composite step if: whitespace around ${{ }}, empty if forms, load-time bad if. findings/yw_gen6.py\n')
with open(os.path.join(FX, 'difftest.json'), 'w') as f:
    json.dump({'lci_args': ['--parallel', '1']}, f)
