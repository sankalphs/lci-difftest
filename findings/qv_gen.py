#!/usr/bin/env python3
"""QV: generate fixtures qv-fz (server join/format/toJSON text in job names and matrix values,
default leg names) and qv-call (reusable-workflow input typing).
Usage: python findings/qv_gen.py"""
import json, os, shutil, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def q(s):
    out = json.dumps(s, ensure_ascii=False)
    return ''.join('\\u%04x' % ord(ch) if (unicodedata.category(ch) in ('Cc', 'Cf', 'Zl', 'Zp', 'Cs') and ch not in '\n\t')
                   else ch for ch in out)


def sq(s):
    return "'" + s.replace("'", "''") + "'"


STEP_RUN = r'''for n in %s; do v="${!n}"; v="${v//$'\r'/\\r}"; v="${v//$'\n'/\\n}"; printf 'DIFF::%%s=%%s\n' "$n" "$v"; done'''

# ---------- part 1: safe cases, matrix sink "<${{ e }}>" (server) and step env (runner) ----------
JOIN_SAFE = [
    "join(fromJSON('[1,null,true,false,\"a\"]'))",
    "join(fromJSON('[1,null,true]'), '-')",
    "join(fromJSON('[{},[]]'), '-')",
    "join(fromJSON('[{\"a\":1},[1,2]]'))",
    "join(fromJSON('[1.0,1e21,0.1,1e-7,1.50]'), ' ')",
    "join(fromJSON('[12345678901234567,0.30000000000000004]'), ' ')",
    "join(fromJSON('[\"a\",\"b\"]'), 1)",
    "join(fromJSON('[\"a\",\"b\"]'), 1.5)",
    "join(fromJSON('[\"a\",\"b\"]'), true)",
    "join(fromJSON('[\"a\",\"b\"]'), null)",
    "join(fromJSON('[\"a\",\"b\"]'), '')",
    "join(fromJSON('[\"a\",\"b\"]'), '<&>')",
    "join(fromJSON('[\"a\",\"b\"]'), 0xFFFFFFFF)",
    "join(fromJSON('[\"a\",\"b\"]'), 1e21)",
    "join(fromJSON('[\"a\",\"b\"]'), 0.1)",
    "join(fromJSON('[\"a\",\"b\"]'), fromJSON('null'))",
    "join('abc', '-')",
    "join('abc')",
    "join(1.50)",
    "join(1.50, '-')",
    "join(true)",
    "join(null)",
    "join(null, '-')",
    "join(fromJSON('{\"a\":1}'))",
    "join(fromJSON('[]'), '-')",
    "join(fromJSON('[]'))",
    "join(fromJSON('[null]'), '-')",
    "join(fromJSON('[null,null]'), '-')",
    "join(fromJSON('[[\"a\",\"b\"]]'))",
    "join(fromJSON('[\"<\",\">\"]'), '&')",
    "join(fromJSON('[{\"a\":1},{\"a\":2}]').*.a, '+')",
    "join(fromJSON('{\"b\":1,\"a\":2}').*, '+')",
    "join(fromJSON('{\"a\":1,\"A\":2}').*, '+')",
    "join(fromJSON('[1,2]'), format('{0}', 0xFFFFFFFF))",
    "join(fromJSON('[\" a \",\"b \"]'), ' ')",
    "join(fromJSON('[1]'), '-')",
    "join(fromJSON('[\"x\"]'), fromJSON('{}'))",
    "join(fromJSON('[\"é\",\"😀\"]'), '中')",
    "join(fromJSON('[1e21]'))",
    "join(fromJSON('[0xFF]'))" if False else "join(fromJSON('[255]'), ',')",
    "join(fromJSON('[\"a\",\"b\",\"c\"]'), ', ')",
    "join(fromJSON('[true,false]'), fromJSON('true'))",
]
CONV_SAFE = [
    "fromJSON('[1,2]')", "fromJSON('{}')", "fromJSON('[]')", "fromJSON('{\"a\":[1]}')", "null", "true", "false",
    "1.0", "1e21", "0.1", "1e-7", "12345678901234567", "fromJSON('1.50')", "fromJSON('null')",
    "fromJSON('[1]')[0]", "fromJSON('[[1]]')[0]", "fromJSON('\"\"')", "1 == 1", "'a' || fromJSON('[1]')",
    "fromJSON('[1]') && fromJSON('{}')", "format('{0}{1}', fromJSON('[]'), fromJSON('{}'))",
    "toJSON(fromJSON('[[],{},[{}],{\"a\":[]}]'))", "toJSON(fromJSON('{\"a\":{\"b\":{\"c\":[1,[2,[3]]]}}}'))",
    "toJSON(fromJSON('{\"b\":1,\"a\":{\"d\":1,\"c\":2}}'))", "toJSON(fromJSON('[\"\\u0000x\"]'))" if False else
    "toJSON(fromJSON('{\"a\\\\b\":\"c\\\"d\"}'))",
    "toJSON(fromJSON('{\"<\":{\"&\":\">\"}}'))", "toJSON(fromJSON('[\"\\u00e9\",\"\\ud83d\\ude00\"]'))",
    "toJSON(fromJSON('[\"\\u001f\",\"\\u007f\"]'))", "toJSON(fromJSON('[\"\\b\\f\\n\\r\\t\"]'))",
    "toJSON(fromJSON('[\"\\/\"]'))", "toJSON(fromJSON('[\"\\u2028\\u2029\"]'))", "toJSON(fromJSON('[\"\\u0027\"]'))",
    "toJSON(fromJSON('{\"a\":null,\"b\":true,\"c\":-1.5e-7}'))", "toJSON(fromJSON('[1E2,1e+2,100.0]'))",
]


def matrix_job(jid, cases):
    lines = ['  %s:' % jid, '    name: %s' % jid, '    runs-on: ubuntu-latest', '    timeout-minutes: 5',
             '    strategy:', '      matrix:']
    for cid, e in cases:
        lines.append('        %s: [%s]' % (cid, q('<${{ %s }}>' % e)))
    lines += ['    steps:', '      - shell: bash', '        timeout-minutes: 1', '        env:']
    for cid, e in cases:
        lines.append('          M_%s: ${{ matrix.%s }}' % (cid, cid))
        lines.append('          R_%s: %s' % (cid, q('<${{ %s }}>' % e)))
    names = ' '.join('M_%s R_%s' % (c, c) for c, _ in cases)
    lines.append('        run: ' + q(STEP_RUN % names))
    return '\n'.join(lines)


def collector(ids):
    lines = ['  sum:', '    needs: [%s]' % ', '.join(ids), '    if: always()', '    runs-on: ubuntu-latest',
             '    steps:', '      - shell: bash', '        run: |']
    for i in ids:
        lines.append('          echo "DIFF::r_%s=${{ needs.%s.result }}"' % (i, i))
    return '\n'.join(lines)


# ---------- part 1: name sink (one job per case, risky allowed) ----------
JOIN_RISKY = [
    "join(fromJSON('[\"a\",\"b\"]'), fromJSON('{}'))", "join(fromJSON('[\"a\",\"b\"]'), fromJSON('[]'))",
    "join(fromJSON('[\"a\",\"b\"]'), fromJSON('[\"x\"]'))", "join(fromJSON('[1]'), fromJSON('x'))",
    "join(fromJSON('[1,2]'), fromJSON('x'))", "join(fromJSON('{\"a\":1}'), '-')",
    "join(fromJSON('[{\"a\":1}]'), '-')", "join(fromJSON('[[1,2]]'), '-')", "join(fromJSON('{}'), fromJSON('x'))",
    "join('ab', fromJSON('x'))", "join(fromJSON('[]'), fromJSON('x'))",
]
WHOLE = ["1.50", "1e21", "true", "fromJSON('0.1')", "12345678901234567", "1e-7", "format('{0}', false)"]
WS = [("w1", "toJSON(fromJSON('[1,{}]'))"), ("w2", "fromJSON('\"a\\nb\"')"), ("w3", "fromJSON('\"a\\tb\"')"),
      ("w4", "fromJSON('\"a\\rb\"')"), ("w5", "'  a   b  '"), ("w6", "fromJSON('\"\\u00a0x\\u2028y\"')")]
GH_FIELDS = ['run_number', 'run_attempt', 'run_id', 'retention_days', 'artifact_cache_size_limit', 'ref_protected',
             'event.forced', 'event.created', 'event.deleted', 'repository_id', 'repository_owner_id', 'actor_id',
             'secret_source', 'event.size' if False else 'event.head_commit.distinct']


def kind(x):
    return "case(%s == null, 'N', startsWith(toJSON(%s), '\"'), 'S', 'O')" % (x, x)


def gen_nm():
    jobs, ids = [], []

    def job(jid, name, extra='', need=None):
        ids.append(jid)
        s = '  %s:\n    name: %s\n' % (jid, q(name))
        if need:
            s += '    needs: %s\n' % need
        s += extra + '    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::%s=ran"' % jid
        jobs.append(s)

    src = '''  src:
    runs-on: ubuntu-latest
    outputs:
      a: ${{ steps.s.outputs.a }}
      b: ${{ steps.s.outputs.b }}
      c: ${{ steps.s.outputs.c }}
      e: ${{ steps.s.outputs.e }}
      f: ${{ steps.s.outputs.f }}
    steps:
      - id: s
        shell: bash
        run: |
          printf '%s\\n' 'a=<&>é😀' 'b=1.50' 'c=a"b\\c' 'e=true' 'f=0x10' >> "$GITHUB_OUTPUT"'''
    jobs.append(src)
    X = [('x1', "toJSON(needs.src.outputs.a)"), ('x2', "toJSON(needs.src.outputs.c)"),
         ('x3', "join(needs.*.outputs.b)"), ('x4', "needs.src.outputs.b == 1.5"),
         ('x5', "needs.src.outputs.f == 16"), ('x6', "toJSON(needs.src.result)"),
         ('x7', "needs.src.outputs.e == true"), ('x8', "join(needs.src.outputs.*, '|')")]
    for jid, e in X:
        job(jid, '%s [${{ %s }}]' % (jid, e), need='src')
    job('s1', 's1 [${{ toJSON(strategy) }}]')
    job('s2', 's2 [${{ toJSON(strategy) }}]',
        extra='    strategy:\n      fail-fast: false\n      max-parallel: 3\n      matrix:\n        v: [a]\n')
    job('s3', "s3 [${{ join(strategy.*, ',') }}]")
    job('s4', 's4 [${{ strategy.fail-fast }}|${{ strategy.max-parallel }}|${{ strategy.job-index }}|${{ strategy.job-total }}]')
    job('m1', 'm1 [${{ toJSON(matrix) }}]', extra='    strategy:\n      matrix:\n        a: ["<é"]\n')
    job('m2', 'm2 [${{ toJSON(matrix.b) }}|${{ matrix.b }}]', extra='    strategy:\n      matrix:\n        b: [1.50]\n')
    for jid, e in WS:
        job(jid, '%s [${{ %s }}]' % (jid, e))
    for i, e in enumerate(WHOLE):
        job('e%d' % i, '${{ %s }}' % e)
    for i, e in enumerate(JOIN_RISKY):
        job('j%02d' % i, 'j%02d [${{ %s }}]' % (i, e))
    gh = '|'.join('${{ %s }}' % kind('github.' + f) for f in GH_FIELDS)
    job('g1', 'g1 [%s]' % gh)
    # runner copy of the github kinds and strategy text
    rj = '  rn:\n    runs-on: ubuntu-latest\n    steps:\n      - shell: bash\n        env:\n'
    rj += '          G1: %s\n' % q(gh)
    rj += '          S1: ${{ toJSON(strategy) }}\n'
    rj += '        run: ' + q(STEP_RUN % 'G1 S1')
    jobs.append(rj)
    return 'name: qv-nm\non: push\njobs:\n' + '\n'.join(jobs) + '\n' + collector(ids) + '\n'


LEG_YAML = ['1e21', '1.0', '-0', '0.10', '0x10', '0o17', '.5', '+1', '12345678901234567', 'True', "'a  b'", '1E2',
            '0.30000000000000004', '5e-324']
LEG_JSON = '[1e21,1.0,0.1,12345678901234567,true,"<é>",1.5e-7,-1.5,100.0,"a\\"b"]'


def gen_lg():
    y = '''  lg:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        v: [%s]
    steps:
      - shell: bash
        env:
          T: ${{ toJSON(matrix.v) }}
          I: ${{ strategy.job-index }}
        run: echo "DIFF::lg_$I=$T"
''' % ', '.join(LEG_YAML)
    j = '''  lf:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        v: ${{ fromJSON(%s) }}
    steps:
      - shell: bash
        env:
          T: ${{ toJSON(matrix.v) }}
          I: ${{ strategy.job-index }}
        run: echo "DIFF::lf_$I=$T"
''' % sq(LEG_JSON)
    return 'name: qv-lg\non: push\njobs:\n' + y + j


def write(fx, files, cases):
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    for fn, text in files.items():
        with open(os.path.join(d, '.github', 'workflows', fn), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    with open(os.path.join(d, 'README.md'), 'w', encoding='utf-8') as f:
        f.write('# %s\nQV fixture. Generated by findings/qv_gen.py.\n' % fx)
    with open(os.path.join(d, 'cases.json'), 'w', encoding='utf-8') as f:
        json.dump(cases, f, indent=0, ensure_ascii=False)
    with open(os.path.join(d, 'difftest.json'), 'w') as f:
        json.dump({'lci_args': ['--parallel', '1']}, f)
    print(fx, sorted(files), 'cases', len(cases))


def gen_fz():
    cases = [('jn%02d' % i, e) for i, e in enumerate(JOIN_SAFE)] + [('cv%02d' % i, e) for i, e in enumerate(CONV_SAFE)]
    half = (len(cases) + 1) // 2
    mx = 'name: qv-mx\non: push\njobs:\n' + matrix_job('mx0', cases[:half]) + '\n' + matrix_job('mx1', cases[half:]) + '\n'
    allc = dict(cases)
    for i, e in enumerate(JOIN_RISKY):
        allc['j%02d' % i] = e
    write('qv-fz', {'mx.yml': mx, 'nm.yml': gen_nm(), 'lg.yml': gen_lg()}, allc)


# ---------- part 2: reusable-workflow input typing ----------
S_IN = ['1.0', '1e3', '-0', '-0.0', '0.1', '1e21', '12345678901234567', '0.30000000000000004', 'True', 'false',
        '${{ 1.0 }}', '${{ 1e21 }}', '${{ -0 }}', "${{ fromJSON('5') }}", "${{ fromJSON('-0') }}",
        '${{ 12345678901234567 }}', "${{ fromJSON('0.30000000000000004') }}", '${{ 0xFFFFFFFF }}', '${{ 1 == 1 }}',
        "${{ fromJSON('1e-7') }}", '1E21', '.5', '+1', '123456789012345678901234567890',
        "${{ format('{0}', 1.50) }}", '5e-324', '${{ github.run_attempt }}', "${{ toJSON(fromJSON('[1]')) }}",
        "''", "${{ '' }}", "${{ fromJSON('1.50') }}", '1.50', "${{ fromJSON('true') }}", 'TRUE']
N_IN = ['1.0', '1e3', '-0', '0.1', '1e21', '12345678901234567', '0.30000000000000004', "${{ fromJSON('5') }}",
        '${{ -0 }}', "${{ fromJSON('-0') }}", '${{ 12345678901234567 }}', '5e-324', '1e300',
        '${{ 0xFFFFFFFF }}', '-0.0', '1e-7', "${{ fromJSON('1.50') }}", '2147483648', '9007199254740993',
        "${{ fromJSON('0.30000000000000004') }}", '1.50', '${{ 1.50 }}', '0x10', '${{ 0x10 }}']
B_IN = ["${{ fromJSON('true') }}", '${{ 1 == 1 }}', '${{ !0 }}', 'TRUE', 'False', "${{ 'a' == 'A' }}",
        "${{ fromJSON('false') }}", '${{ !fromJSON(\'[]\') }}']
# number compares: input id -> literal
N_CMP = {'n05': '12345678901234567', 'n06': '0.30000000000000004', 'n10': '12345678901234567',
         'n18': '9007199254740993', 'n04': '1e21', 'n02': '-0', 'n11': '5e-324'}
S_CMP = {'s06': '12345678901234567', 's07': '0.30000000000000004', 's05': '1e21', 's15': '12345678901234567'}


def ids():
    return ([('s%02d' % i, 'string', v) for i, v in enumerate(S_IN)] + [('n%02d' % i, 'number', v) for i, v in enumerate(N_IN)]
            + [('b%02d' % i, 'boolean', v) for i, v in enumerate(B_IN)])


def yval(v):
    # plain YAML scalar unless it holds an expression (then a single-quoted YAML string)
    if v.startswith('${{'):
        return "'" + v.replace("'", "''") + "'"
    return v


def callee():
    lines = ['name: qv-callee', 'on:', '  workflow_call:', '    inputs:']
    for i, t, _ in ids():
        lines.append('      %s: {type: %s}' % (i, t))
    lines += ['jobs:', '  show:',
              '    name: %s' % q('cj [${{ inputs.s06 }}|${{ inputs.n05 }}|${{ toJSON(inputs.n04) }}|${{ inputs.b01 }}|${{ inputs.s12 }}]'),
              '    runs-on: ubuntu-latest', '    steps:', '      - shell: bash', '        timeout-minutes: 1', '        env:']
    names = []
    for i, t, _ in ids():
        lines.append('          V_%s: ${{ toJSON(inputs.%s) }}' % (i, i))
        names.append('V_' + i)
    for i, lit in N_CMP.items():
        lines.append('          Q_%s: ${{ inputs.%s == %s }}' % (i, i, lit))
        names.append('Q_' + i)
    for i, lit in S_CMP.items():
        lines.append('          Q_%s: ${{ inputs.%s == %s }}' % (i, i, lit))
        names.append('Q_' + i)
    lines.append('        run: ' + q(STEP_RUN % ' '.join(names)))
    # server sinks: matrix values and a job if:
    lines += ['  mxj:', '    runs-on: ubuntu-latest', '    strategy:', '      matrix:']
    mx = [('k1', 'inputs.n05'), ('k2', 'inputs.n04'), ('k3', 'toJSON(inputs.s06)'), ('k4', 'inputs.n06'),
          ('k5', 'inputs.n02'), ('k6', 'toJSON(inputs.b00)'), ('k7', 'inputs.s13'), ('k8', 'inputs.n13')]
    for k, e in mx:
        lines.append('        %s: [%s]' % (k, q('<${{ %s }}>' % e)))
    lines += ['    steps:', '      - shell: bash', '        env:']
    for k, e in mx:
        lines.append('          %s: ${{ matrix.%s }}' % (k.upper(), k))
    lines.append('        run: ' + q(STEP_RUN % ' '.join(k.upper() for k, _ in mx)))
    lines += ['  ifj:', '    if: ${{ inputs.n05 == 12345678901234567 }}', '    runs-on: ubuntu-latest', '    steps:',
              '      - run: echo "DIFF::ifj=ran"']
    return '\n'.join(lines) + '\n'


def caller():
    lines = ['name: qv-call', 'on: push', 'jobs:', '  call:', '    uses: ./.github/workflows/c.yml', '    with:']
    for i, _, v in ids():
        lines.append('      %s: %s' % (i, yval(v)))
    lines += ['  mid:', '    uses: ./.github/workflows/mid.yml', '    with:', '      n: 12345678901234567',
              '      m: 0.30000000000000004', '      s: 1e21']
    return '\n'.join(lines) + '\n'


def mid():
    return '''name: qv-mid
on:
  workflow_call:
    inputs:
      n: {type: number}
      m: {type: number}
      s: {type: string}
jobs:
  leaf:
    uses: ./.github/workflows/c.yml
    with:
      n05: ${{ inputs.n }}
      n06: ${{ inputs.m }}
      s06: ${{ inputs.n }}
      s07: ${{ inputs.m }}
      s00: ${{ inputs.s }}
'''


RISKY = [('r1', 'n00', "${{ fromJSON('\"5\"') }}"), ('r2', 'n00', '${{ null }}'), ('r3', 's00', '${{ null }}'),
         ('r4', 'b00', '${{ null }}'), ('r5', 's00', "${{ fromJSON('[1]') }}"), ('r6', 's00', "${{ fromJSON('{}') }}"),
         ('r7', 'b00', '${{ github.ref_protected }}'), ('r8', 'n00', '123456789012345678901234567890')]


def gen_call():
    files = {'c.yml': callee(), 'call.yml': caller(), 'mid.yml': mid()}
    for rid, inp, v in RISKY:
        files['%s.yml' % rid] = ('name: qv-%s\non: push\njobs:\n  %s:\n    uses: ./.github/workflows/c.yml\n'
                                 '    with:\n      %s: %s\n') % (rid, rid, inp, yval(v))
    files['creq.yml'] = '''name: qv-creq
on:
  workflow_call:
    inputs:
      x: {type: string, required: true}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::creq=${{ inputs.x }}"
'''
    files['r9.yml'] = 'name: qv-r9\non: push\njobs:\n  r9:\n    uses: ./.github/workflows/creq.yml\n'
    files['cdef.yml'] = '''name: qv-cdef
on:
  workflow_call:
    inputs:
      a: {type: string, default: A}
      b: {type: string, default: '${{ inputs.a }}-x'}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          B: ${{ toJSON(inputs.b) }}
        run: echo "DIFF::cdef_b=$B"
'''
    files['ra.yml'] = 'name: qv-ra\non: push\njobs:\n  ra:\n    uses: ./.github/workflows/cdef.yml\n    with:\n      a: Z\n'
    files['cdg.yml'] = '''name: qv-cdg
on:
  workflow_call:
    inputs:
      g: {type: string, default: '${{ github.event_name }}-${{ github.ref_name }}'}
      h: {type: number, default: '${{ github.run_attempt }}'}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          G: ${{ toJSON(inputs.g) }}
          H: ${{ toJSON(inputs.h) }}
        run: echo "DIFF::cdg_g=$G" && echo "DIFF::cdg_h=$H"
'''
    files['rb.yml'] = 'name: qv-rb\non: push\njobs:\n  rb:\n    uses: ./.github/workflows/cdg.yml\n'
    write('qv-call', files, {i: '%s <- %s' % (t, v) for i, t, v in ids()})


if __name__ == '__main__':
    gen_fz()
    gen_call()
