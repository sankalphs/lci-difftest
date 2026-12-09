#!/usr/bin/env python3
"""UP generator: expression edge cases, round 2.

python findings/up_gen.py   -> writes fixtures/up-val1, up-load1, up-site1
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sq(s):
    return "'" + s.replace("'", "''") + "'"


HEAD = """name: {name}
on: push
jobs:
  c:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        include:
          - os: ubuntu-latest
            os-name: lin
          - os: windows-latest
            os-name: win
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    steps:
      - id: o
        run: |
          echo "a-b=dash" >> "$GITHUB_OUTPUT"
          echo "x=1" >> "$GITHUB_OUTPUT"
      - id: sk
        if: false
        run: echo skipped
"""


def step(key, tmpl):
    extra = ("          A-B: dash\n          A.B: dot\n          'A B': space\n") if 'env' in tmpl else ''
    return (f"      - id: c{key}\n"
            f"        if: always()\n"
            f"        continue-on-error: true\n"
            f"        env:\n" + extra +
            f"          V: {sq(tmpl)}\n"
            f"        run: V=\"${{V//$'\\n'/}}\"; printf 'DIFF::{key}=[%s]\\n' \"$V\"\n")


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def raw(e):
    return '${{ ' + e + ' }}'


def tj(e):
    return '${{ toJSON(' + e + ') }}'


# ---------------- up-val1: values in env: ----------------
LIT = [
    '0x1F', '0x1f', '0x0', '0x7FFFFFFF', '0x80000000', '0xFFFFFFFF', '0xFFFFFFFE', '0xabcdef',
    '0o17', '0o777', '0o0',
    '1e3', '1E3', '1e-3', '1.5e2', '2.5E+2', '1e308', '1e15', '1e16',
    '9007199254740993', '9007199254740992', '123456789012345678', '2147483647', '2147483648',
    '4294967296', '0.1', '0.30000000000000004', '1.0', '100.0', '123456789012345.6',
    '0.000001', '0.0000001', '-1', '-1.5', '-1e3', '-0.0',
    'NaN', 'Infinity',
    "'it''s'", "''''", "''''''", "'\\u0041'", "'\\n'", "'a''''b'", "''", "'ß'", "' '",
    'true', 'false', 'null',
]
CMP = [
    '0x1F == 31', "0x1F == '31'", "0x1F == '0x1F'", "'0x1f' == 31", '0xFFFFFFFF == -1',
    "0xFFFFFFFF == '0xFFFFFFFF'", "'0xFFFFFFFF' == -1", '0x80000000 < 0',
    "0o17 == '0o17'", '0o17 == 15', "1e3 == '1e3'", "1e3 == '1000'", "1e3 == ' 1000 '",
    '9007199254740993 == 9007199254740992', "'9007199254740993' == 9007199254740992",
    "9007199254740993 == '9007199254740992'", "'9007199254740993' == '9007199254740992'",
    'Infinity > 9007199254740993', "'Infinity' == Infinity",
    "'-Infinity' < 0",
    'NaN == NaN', 'NaN != NaN', 'NaN < 1', 'NaN > 1', 'NaN <= NaN', 'NaN >= 1', "'NaN' == NaN",
    "fromJSON('NaN') == NaN", "fromJSON('NaN') != fromJSON('NaN')", 'NaN == null', "NaN == ''",
    'null == 0', "'' == 0", "'' == null", 'null == false', 'null < 1', 'null > -1', "'' < 1",
    "'abc' < 'ABD'", "'ABC' < 'abd'", "'abc' == 'ABC'", "'a' < 'B'", "'B' < 'a'",
    "'I' == 'ı'", "'i' == 'İ'", "'ı' == 'I'", "'İ' == 'I'", "'ß' == 'SS'", "'ß' == 'ss'",
    "fromJSON('[]') == fromJSON('[]')", "fromJSON('[]') != fromJSON('[]')", "fromJSON('[]') == ''",
    "fromJSON('{}') == 0", "fromJSON('[]') < 1", "fromJSON('{}') == fromJSON('{}')",
    "true == 1", "true == '1'", "true == 'true'", "false == ''", "false == '0'", "true == 0x1",
    "1 == '1.0'", "1 == '01'", "1 == ' 1 '", "0 == '-0'", "0 == '0x0'", "16 == '0x10'",
]
LOG = [
    "true && fromJSON('[1]')", "'' || fromJSON('{\"a\":1}')", '0 || null', 'null || 0', "NaN || 'x'",
    "0x0 || 'x'", "-0.0 || 'x'", "'0' || 'x'", "0.0 || 'x'", "0xFFFFFFFF && 'y'",
    "!NaN", "!0x0", "!'0'", "!fromJSON('[]')", "!fromJSON('{}')", "!' '", "!!'false'", "!!null",
    "fromJSON('[]') && 'y'", "fromJSON('{}') || 'n'", "!Infinity",
]
FN = [
    "format('{{}}')", "format('{{{0}}}', 1)", "format('{0}{0}', 'a')", "format('{1}', 'a')",
    "format('{ 0 }', 'a')", "format('{0}', 0x1F)", "format('{0}', 1e3)", "format('{0}', 9007199254740993)",
    "format('{0}', 0xFFFFFFFF)", "format('{0}', NaN)", "format('{0}', Infinity)", "format('{0}', fromJSON('[1]'))",
    "format('{0}', fromJSON('{}'))", "format('{0}', null)", "format(1, 2)", "format(null)", "format(0x1F)",
    "format('{0}', true)", "format('{0}', 0.1)",
    "format('{0}{1}{2}', 'a', 0x10, false)", "format('}}{{')", "format('{0}', 'it''s')",
    "join(null)", "join('abc')", "join('abc', '-')", "join(fromJSON('[[1,2],3]'))",
    "join(fromJSON('[{\"a\":1},null,true,1.5]'))", "join(fromJSON('[1,2]'), 0)", "join(fromJSON('[1,2]'), null)",
    "join(fromJSON('[1,2]'), 0x1F)", "join(fromJSON('[1,2]'), 1e3)", "join(fromJSON('[1,2]'), NaN)",
    "join(fromJSON('[NaN,Infinity]'))", "join(fromJSON('[1e21,1e-7]'))", "join(0x1F)", "join(1e3, '-')",
    "join(fromJSON('{\"a\":1}'))", "join(fromJSON('[\"a\",\"b\"]'), fromJSON('[\"-\"]'))",
    "contains(fromJSON('[1,\"1\",null,true]'), '1')", "contains(fromJSON('[31]'), 0x1F)",
    "contains(fromJSON('[\"31\"]'), 0x1F)", "contains(fromJSON('[\"0x1F\"]'), 31)", "contains('0x1F', 0x1F)",
    "contains(0x1F, '3')", "startsWith(1e3, '1000')", "startsWith(9007199254740993, '9.0')",
    "endsWith(0xFFFFFFFF, '1')", "startsWith(0xFFFFFFFF, '-')", "contains(null, '')", "contains(fromJSON('[null]'), null)",
    "contains(fromJSON('[null]'), '')", "contains(fromJSON('[null]'), 0)", "contains(fromJSON('[NaN]'), NaN)",
    "contains(fromJSON('[[1]]'), fromJSON('[1]'))", "contains('ı', 'I')", "contains('I', 'ı')",
    "contains('straße', 'SS')", "contains('İ', 'i')", "startsWith('', '')", "contains('abc', '')",
    "contains(fromJSON('[]'), '')", "endsWith(NaN, 'N')", "contains(Infinity, 'fin')",
    "contains(fromJSON('[1e3]'), '1000')", "contains(fromJSON('[\"1e3\"]'), 1000)",
    "contains(true, 'ru')", "contains(fromJSON('[true]'), 'TRUE')", "contains(fromJSON('{\"a\":1}'), 'a')",
]
PROP = [
    "github['event']['head_commit']['id'] == github.sha", "github['EVENT']['HEAD_COMMIT']['ID'] == github.sha",
    "github.event['head_commit'].id == github.sha", "github['event_name']", "github['Event_Name']",
    "github.event.commits[-1]", "github.event.nope[0]", "github.event.nope.x", "fromJSON('null')[0]",
    "fromJSON('null').a", "fromJSON('\"abc\"')[0]", "fromJSON('\"abc\"').length", "fromJSON('[1,2]').length",
    "fromJSON('{\"length\":5}').length", "fromJSON('{\"a-b\":1}')['a-b']", "fromJSON('{\"a-b\":1}').a-b",
    "fromJSON('{\"a.b\":1}')['a.b']", "fromJSON('{\"a.b\":1}').a.b", "fromJSON('{\"a b\":1}')['a b']",
    "fromJSON('{\"\":1}')['']", "fromJSON('{\"0\":\"z\"}')[0]", "fromJSON('{\"0\":\"z\"}')['0']",
    "fromJSON('{\"0\":\"z\"}')[0.0]", "fromJSON('{\"1\":\"z\"}')[true]", "fromJSON('{\"true\":\"z\"}')[true]",
    "fromJSON('{\"null\":\"z\"}')[null]", "fromJSON('{\"31\":\"z\"}')[0x1F]", "fromJSON('{\"1000\":\"z\"}')[1e3]",
    "fromJSON('[10,20,30]')[0x1]", "fromJSON('[10,20,30]')[1e0]", "fromJSON('[10,20,30]')['0x1']",
    "fromJSON('[10,20,30]')[0xFFFFFFFF]", "fromJSON('[10,20,30]')[NaN]", "fromJSON('[10,20,30]')[Infinity]",
    "fromJSON('[10,20,30]')['1e0']", "fromJSON('[10,20,30]')[' 2 ']", "fromJSON('[10,20,30]')[null]",
    "fromJSON('{\"a\":{\"x\":1},\"b\":{\"x\":2}}').*.x", "fromJSON('{\"a\":1,\"b\":2}').*",
    "fromJSON('{\"a\":{\"b\":{\"c\":1}}}').a.b.c", "fromJSON('{\"a\":{\"b\":{\"c\":1}}}')['a']['b']['c']",
    "fromJSON('{\"a\":{\"b\":{\"c\":1}}}').a['b'].c", "fromJSON('{\"A\":1}').a", "fromJSON('{\"a\":1}')['A']",
    "env['A-B']", "env.A-B", "env['A.B']", "env['A B']", "env.a-b", "matrix['os-name']", "matrix.os-name",
    "matrix['OS-NAME']", "steps.nope.outputs.x", "steps.nope", "steps.nope.outputs", "steps.nope.outputs.x == null",
    "steps.nope.outputs.x == ''", "steps['nope'].outputs['x']", "steps.nope.outcome", "steps.sk.outputs.x",
    "steps.sk.outcome", "steps.sk.outputs", "steps.later", "steps.later.outputs.x", "steps.o.outputs.a-b",
    "steps.o.outputs['a-b']", "steps.o.outputs.A-B", "steps.o.outputs.X", "steps['O'].outputs.x",
    "steps.o.outputs.*", "steps.*.outcome", "steps.o['outputs']['x']", "steps.o.outputs.x[0]",
    "steps.o.outputs.nope", "steps.o.nope", "matrix.*", "strategy['fail-fast']", "strategy.fail-fast",
    "runner['OS'] == runner.os", "job['status']", "github.event.head_commit.author.*", "github.nope",
    "github.event.head_commit['ID'] == github.sha",
]


def build_val():
    d = os.path.join(ROOT, 'fixtures', 'up-val2')
    shutil.rmtree(d, ignore_errors=True)
    groups = {'lit': ('L', LIT, True), 'cmp': ('C', CMP, False), 'log': ('G', LOG, True),
              'fn': ('F', FN, True), 'prop': ('P', PROP, True)}
    readme = ['# up-val2', '', 'Expression values in env: (UP round 2). Case keys:', '']
    import re
    nf = re.compile(r'\b(NaN|Infinity)\b|\b0o\d|\d[eE]\+')
    nftext = HEAD.format(name='up-nf')
    for wf, (pfx, cases, both) in groups.items():
        text = HEAD.format(name='up-' + wf)
        for i, e in enumerate(cases, 1):
            k = f'{pfx}{i:03d}'
            if nf.search(re.sub(r"'(?:[^']|'')*'", "''", e)):
                # 5b2d0a9 refuses NaN/Infinity/0o/e+ literals at load (#82): own file
                for kk, t in ((k + 'r', raw(e) + '|'), (k + 'j', tj(e))) if both else ((k, tj(e)),):
                    nftext += step(kk, t)
                readme.append(f'- {k} (nf.yml): `{e}`')
                continue
            if both:
                text += step(k + 'r', raw(e) + '|')
                text += step(k + 'j', tj(e))
            else:
                text += step(k, tj(e))
            readme.append(f'- {k}: `{e}`')
        if wf == 'prop':
            text += ("      - id: later\n        run: echo \"x=late\" >> \"$GITHUB_OUTPUT\"\n")
        w(os.path.join(d, '.github', 'workflows', wf + '.yml'), text)
    w(os.path.join(d, '.github', 'workflows', 'nf.yml'), nftext)
    w(os.path.join(d, 'README.md'), '\n'.join(readme) + '\n')
    w(os.path.join(d, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}))


# ---------------- up-load1: one workflow file per lexer case ----------------
LOAD = [
    'True', 'NULL', 'FALSE', 'Null', 'nan', 'infinity', 'NAN', '0X1F', '0xG', '1e', '0b101', '-0o17',
    '1.2.3', '0x', '-NaN', "'abc'[0]", '- 1', '1e+', '00x1', '0o8', '0o40000000000', '0x1F.a',
    '1e3.5', '0x1F[0]', '+0x1F', '.e1', '1..2', '0x1F == 0X1F', '-Infinity', '- Infinity',
    '!-1', '!+1', '--1', '1-1', '0xffffffff_', '1 1', 'NaN[0]', "fromJSON('[1]')[0x1F]",
    'Infinity.x', '1e400', '-1e400', '0o', 'TRUE == true', 'github.True', 'env.NULL',
    '1e309', '1e-400', '-0x0', '0o20000000000', '1e309 > 1e308', '1e-400 == -0.0',
]


def build_load():
    d = os.path.join(ROOT, 'fixtures', 'up-load1')
    shutil.rmtree(d, ignore_errors=True)
    readme = ['# up-load1', '', 'One workflow file per lexer case (load-time).', '']
    for i, e in enumerate(LOAD, 1):
        k = f'X{i:03d}'
        text = (f"name: up-{k}\non: push\njobs:\n  c:\n    strategy:\n      matrix:\n"
                f"        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{{{ matrix.os }}}}\n"
                f"    defaults:\n      run:\n        shell: bash\n    steps:\n"
                + step(k + 'r', raw(e) + '|') + step(k + 'j', tj(e)))
        w(os.path.join(d, '.github', 'workflows', k.lower() + '.yml'), text)
        readme.append(f'- {k}: `{e}`')
    w(os.path.join(d, 'README.md'), '\n'.join(readme) + '\n')
    w(os.path.join(d, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}))



# ---------------- up-site1: where typed results show (harness `all`) ----------------
NAMES = ["N01 ${{ 0x1F }}", "N02 ${{ 0xFFFFFFFF }}", "N03 ${{ 1e3 }}", "N04 ${{ 9007199254740993 }}",
         "N05 ${{ 0.1 }}", "N06 ${{ -0.0 }}", "N07 ${{ fromJSON('[1]') }}", "N08 ${{ true && fromJSON('{}') }}",
         "N09 ${{ null }}|", "N10 ${{ 1 == 1 }}", "N11 ${{ matrix.os-name }}", "N12 ${{ steps.nope.outputs.x }}|",
         "${{ 0x1F }}", "${{ true }}", "${{ fromJSON('[1,2]') }}", "${{ format('{0}', 1e3) }}",
         "N17 ${{ 'it''s' }}", "N18 ${{ 2147483648 }}", "N19 ${{ 123456789012345678 }}", "N20 ${{ 1e21 }}",
         "N21 ${{ 0.000001 }}", "N22 ${{ 1e-7 }}", "${{ 0xFFFFFFFF }}", "${{ -1.5 }}", "${{ null }}",
         "N26 ${{ fromJSON('{\"a\":1}').a }}", "N27 ${{ 0x80000000 }}", "N28 ${{ 1.0 }}", "N29 ${{ 100.0 }}"]
WITHS = ["${{ 0x1F }}", "${{ 0xFFFFFFFF }}", "${{ 1e3 }}", "${{ 9007199254740993 }}", "${{ -0.0 }}",
         "${{ true && fromJSON('[1,2]') }}", "${{ null }}", "${{ fromJSON('{\"a\":1}') }}", "${{ 0.1 }}",
         "${{ 1e21 }}", "${{ '' || 0 }}", "${{ false }}", "${{ 1 == 1 }}", "${{ 0x0 && 'y' }}",
         "x${{ 0xFFFFFFFF }}", "${{ fromJSON('1e3') }}", "${{ 2147483648 }}", "${{ 1.0 }}", "${{ -1.5 }}"]
IFS = ["0x0", "0xFFFFFFFF", "-0.0", "0.0", "1e-7", "'0'", "fromJSON('[]')", "fromJSON('{}')", "null",
       "steps.nope.outputs.x", "${{ 0x0 }}", "${{ -0.0 }}", "matrix.os-name", "9007199254740993 == 9007199254740992",
       "0xFFFFFFFF == -1", "'' || 0x0", "0x80000000 < 0", "!0xFFFFFFFF", "${{ 0x1 }}", "0x1 && 0x0",
       "fromJSON('0.0')", "fromJSON('-0')", "${{ 'x' == 'X' }}", "1e3 == '1000'", "${{ 1e3 }} == 1000"]
COE = ["${{ 0x1 }}", "${{ 1e0 }}", "${{ 0xFFFFFFFF }}", "${{ fromJSON('true') }}", "${{ -0.0 }}", "${{ 1 }}",
       "${{ 0 }}", "${{ 1 == 1 }}", "${{ fromJSON('1') }}", "${{ 0x0 }}"]
TMO = ["${{ 0x1 }}", "${{ 1e0 }}", "${{ 0xFFFFFFFF }}", "${{ -0.0 }}", "${{ fromJSON('2') }}", "${{ 0x0 }}",
       "${{ 1 == 1 }}"]
WDS = ["${{ 0x1F }}", "${{ 1e3 }}", "${{ 0xFFFFFFFF }}", "${{ 0.1 }}", "${{ 9007199254740993 }}", "${{ 1e21 }}",
       "${{ -0.0 }}", "${{ 0x0 || 'zz' }}", "${{ 1.0 }}"]

SITE_HEAD = """name: {name}
on: push
jobs:
"""
JOB = """  {jid}:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        include:
          - os: ubuntu-latest
            os-name: lin
          - os: windows-latest
            os-name: win
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
{extra}    steps:
"""


def plain(v):
    return sq(v)


def build_site():
    d = os.path.join(ROOT, 'fixtures', 'up-site1')
    shutil.rmtree(d, ignore_errors=True)
    wf = os.path.join(d, '.github', 'workflows')
    # names + if + with + working-directory: one job each (no case fails the job)
    t = SITE_HEAD.format(name='up-names')
    t += JOB.format(jid='nm', extra='')
    for i, n in enumerate(NAMES, 1):
        t += f"      - name: {plain(n)}\n        run: echo 'DIFF::n{i:02d}=ok'\n"
    t += JOB.format(jid='iff', extra='')
    for i, c in enumerate(IFS, 1):
        t += f"      - name: if{i:02d}\n        if: {plain(c)}\n        run: echo 'DIFF::i{i:02d}=ran'\n"
    t += JOB.format(jid='wth', extra='').replace('    steps:\n', '    steps:\n      - uses: actions/checkout@v4\n')
    for i, v in enumerate(WITHS, 1):
        t += (f"      - name: w{i:02d}\n        if: always()\n        continue-on-error: true\n"
              f"        uses: ./.github/actions/echo\n        with:\n          k: w{i:02d}\n          v: {plain(v)}\n")
    t += JOB.format(jid='wd', extra='')
    t += "      - run: mkdir -p 31 1000 -- -1 0.1 9.00719925474099E+15 1E+21 -0 0 zz 1 1.0\n"
    for i, v in enumerate(WDS, 1):
        t += (f"      - name: d{i:02d}\n        if: always()\n        continue-on-error: true\n"
              f"        working-directory: {plain(v)}\n        run: echo \"DIFF::d{i:02d}=$(basename \"$PWD\")\"\n")
    w(os.path.join(wf, 'names.yml'), t)
    # continue-on-error / timeout-minutes: one job per case
    t = SITE_HEAD.format(name='up-coe')
    for i, v in enumerate(COE, 1):
        t += JOB.format(jid=f'ce{i:02d}', extra='')
        t += (f"      - id: s\n        continue-on-error: {plain(v)}\n        run: exit 3\n"
              f"      - if: always()\n        run: echo 'DIFF::ce{i:02d}=${{{{ steps.s.outcome }}}}/${{{{ steps.s.conclusion }}}}'\n")
    w(os.path.join(wf, 'coe.yml'), t)
    t = SITE_HEAD.format(name='up-tmo')
    for i, v in enumerate(TMO, 1):
        t += JOB.format(jid=f'tm{i:02d}', extra='')
        t += (f"      - id: s\n        timeout-minutes: {plain(v)}\n        run: echo 'DIFF::tm{i:02d}=ran'\n"
              f"      - if: always()\n        run: echo 'DIFF::tm{i:02d}o=${{{{ steps.s.outcome }}}}'\n")
    w(os.path.join(wf, 'tmo.yml'), t)
    # job name (server rules) + job outputs
    t = SITE_HEAD.format(name='up-job')
    t += JOB.format(jid='jn', extra="    name: 'JN ${{ 0xFFFFFFFF }} ${{ 1e3 }} ${{ 9007199254740993 }} ${{ 0.1 }} ${{ -0.0 }} ${{ 1e21 }} ${{ matrix.os }}'\n")
    t += "      - run: echo 'DIFF::jn=ok'\n"
    t += JOB.format(jid='jo', extra="""    outputs:
      a: ${{ 0xFFFFFFFF }}
      b: ${{ 1e3 }}
      c: ${{ 9007199254740993 }}
      d: ${{ -0.0 }}
      e: ${{ 0x0 || null }}
      f: ${{ 1 == 1 }}
""")
    t += "      - run: echo ok\n"
    t += """  use:
    needs: jo
    runs-on: ubuntu-latest
    steps:
      - run: echo 'DIFF::jo=${{ toJSON(needs.jo.outputs) }}' | tr -d '\\n '
"""
    w(os.path.join(wf, 'job.yml'), t)
    act = """name: echo
inputs:
  k:
    required: true
  v:
    required: false
  d:
    required: false
    default: '${{ 0xFFFFFFFF }}|${{ 1e3 }}|${{ 9007199254740993 }}'
runs:
  using: composite
  steps:
    - shell: bash
      env:
        V: ${{ inputs.v }}
        J: ${{ toJSON(inputs.v) }}
        D: ${{ inputs.d }}
      run: |
        J="${J//$'\\n'/}"
        printf 'DIFF::%s=[%s]\\n' "${{ inputs.k }}" "$V"
        printf 'DIFF::%sj=[%s]\\n' "${{ inputs.k }}" "$J"
        printf 'DIFF::%sd=[%s]\\n' "${{ inputs.k }}" "$D"
"""
    w(os.path.join(d, '.github', 'actions', 'echo', 'action.yml'), act)
    w(os.path.join(d, 'README.md'), '# up-site1\\n\\nTyped expression results at step name, if, with, working-directory, continue-on-error, timeout-minutes, job name, job outputs.\\n')
    w(os.path.join(d, 'difftest.json'), json.dumps({'lci_args': ['--parallel', '1']}))


if __name__ == '__main__':
    import sys
    for b in sys.argv[1:] or ['val', 'load', 'site']:
        globals()['build_' + b]()
    print('ok')
