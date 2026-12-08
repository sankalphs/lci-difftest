"""YW: writes fixtures/yw-misc2 from the case lists of yw_gen5.py.

One workflow file per case family; every case step has if: always() (an env: error fails the job).
case() forms that GitHub may check at load go one per file (cl-*.yml). if: short-circuit forms
run in their own job without a failed step before them.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'yw-misc2')
src = open(os.path.join(ROOT, 'findings', 'yw_gen5.py'), encoding='utf-8').read()
body = src[src.index('C = []'):src.index('wf = {')]
FAMS = {'format templates as literals': 'fmt', 'format templates from env (not literal)': 'fmt',
        'short-circuit with errors in the unused operand': 'sc', 'indexes': 'idx',
        'contains / join / starts': 'fn', 'toJSON / fromJSON forms': 'json',
        'short-circuit where the unused operand is a call or compare that lci rewrites': 'sc', 'case()': 'cs'}
# tag each c(...) call with the family of the comment above it
out, fam = [], None
for line in body.splitlines():
    m = re.match(r'^# (.*)$', line)
    if m:
        fam = FAMS[m.group(1)]
    out.append(line.replace('c(', 'c(%r, ' % fam, 1) if re.match(r'\s*c\(', line) else line)
body = '\n'.join(out)
body = body.replace('def c(e):\n    C.append(e)', 'def c(f, e):\n    C.append((f, e))')
ns = {}
exec(body, ns)
# case() is refused at load by lci 5b2d0a9 (#128, fixed later in aeef119b); 'abc'[0] is refused at load.
C = [(f, e) for f, e in ns['C'] if 'case(' not in e.lower() and "'abc'[0]" not in e]
ENV = {'T1': 'a}b', 'T2': '{+1}', 'T3': '{-0}', 'T4': '{0}}}{{', 'T5': '{0:x}', 'T6': '{ 0}',
       'T7': '{0 }', 'T8': '{00}', 'T9': '{-1}', 'T10': '}{0}', 'T11': '{0:}', 'T12': '{}',
       'T13': '{0}', 'T14': '{1}', 'T15': '{{0}', 'T16': '{0}}', 'T17': '{256}', 'T18': '{٠}',
       'N': '1', 'E': '', 'S': ' x '}
# case() forms with a literal non-boolean predicate or that cannot be evaluated: one file each
LOADY = {"case(1, 'a', 'b')", "case(0, 'a', 'b')", "case('x', 'a', 'b')", "case('', 'a', 'b')",
         "case('true', 'a', 'b')", "case(null, 'a', 'b')", "case(true && 'x', 'a', 'b')"}
EXTRA_LOADY = []


def q(v):
    return "'" + v.replace("'", "''") + "'"


def head(name):
    L = ['name: %s' % name, 'on: push', 'env:']
    L += ['  %s: %s' % (k, q(v)) for k, v in ENV.items()]
    L += ['jobs:']
    return L


def job(L, jid, cases):
    L += ['  %s:' % jid, '    strategy:', '      fail-fast: false', '      matrix:',
          '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
          '    defaults:', '      run:', '        shell: bash', '    steps:']
    for cid, e in cases:
        L += ['      - id: %s' % cid, '        if: always()', '        continue-on-error: true', '        env:',
              '          V: %s' % q('${{ %s }}' % e), '        run: printf "DIFF::%s=[%%s]\\n" "$V"' % cid]
    L += ['      - if: always()', '        run: |']
    L += ['          echo "DIFF::%s.o=${{ steps.%s.outcome }}"' % (cid, cid) for cid, _ in cases]


wfd = os.path.join(FX, '.github', 'workflows')
if os.path.isdir(wfd):
    for f in os.listdir(wfd):
        os.remove(os.path.join(wfd, f))
os.makedirs(wfd, exist_ok=True)
fams, table = {}, {}
for i, (f, e) in enumerate(C):
    cid = 'm%03d' % i
    table[cid] = e
    if e in LOADY:
        fams['cl-' + cid] = [(cid, e)]
    else:
        fams.setdefault(f, []).append((cid, e))
for j, e in enumerate(EXTRA_LOADY):
    cid = 'x%02d' % j
    table[cid] = e
    fams['cl-' + cid] = [(cid, e)]
for f, cases in fams.items():
    L = head('misc-' + f)
    job(L, 'c', cases)
    if f == 'sc':
        L += ['  ifsc:', '    strategy:', '      fail-fast: false', '      matrix:',
              '        os: [ubuntu-latest, windows-latest]', '    runs-on: ${{ matrix.os }}',
              '    defaults:', '      run:', '        shell: bash', '    steps:']
        ifs = ["false && fromJSON('x')", "success() || fromJSON('x')", "!success() && fromJSON('x')",
               "always() || fromJSON('x')", "fromJSON('x') && false", "${{ false }} && fromJSON('x')",
               "false && fromJSON('x') == 1", "false && format('{9}', 1)"]
        for k, e in enumerate(ifs):
            table['i%02d' % k] = 'if: ' + e
            L += ['      - id: i%02d' % k, '        continue-on-error: true', '        if: %s' % q(e),
                  '        run: echo "DIFF::i%02d=ran"' % k]
        L += ['      - if: always()', '        run: |', '          echo "DIFF::ifEND=${{ job.status }}"']
        L += ['          echo "DIFF::i%02d.o=${{ steps.i%02d.outcome }}"' % (k, k) for k in range(len(ifs))]
    with open(os.path.join(wfd, f + '.yml'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(L) + '\n')
with open(os.path.join(ROOT, 'findings', 'yw_misc2_cases.json'), 'w', encoding='utf-8') as fh:
    json.dump(table, fh, ensure_ascii=False, indent=0)
with open(os.path.join(FX, 'README.md'), 'w', encoding='utf-8') as fh:
    fh.write('YW misc expression cases, one file per family (findings/yw_gen7.py). cl-*.yml: one case each.\n')
with open(os.path.join(FX, 'difftest.json'), 'w') as fh:
    json.dump({'lci_args': ['--parallel', '1']}, fh)
print(len(table), 'cases', len(fams), 'files')
