"""VH: write fixtures/vh-fuzz1 (local reusable workflow cases, one case per file).

  python findings/vh_gen.py [fixture]

Callees are _cNN*.yml. Markers: DIFF::cNN_<key>=<value>; JSON values are one line
(newlines removed, blanks squeezed) so vh_tool norm_val can parse them.
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'vh-fuzz1'
FILES = {}


def pr(prefix, items, indent=6, name='show'):
    """A bash step that prints DIFF::<prefix>_<k>=<one-line value> for (k, expr) items."""
    sp = ' ' * indent
    lines = [f'{sp}- name: {name}', f'{sp}  shell: bash', f'{sp}  env:']
    for i, (k, e) in enumerate(items):
        lines.append(f"{sp}    V{i}: ${{{{ {e} }}}}")
    lines.append(f'{sp}  run: |')
    for i, (k, e) in enumerate(items):
        lines.append(f'{sp}    printf \'DIFF::{prefix}_{k}=%s\\n\' "$(printf \'%s\' "$V{i}" | tr -d \'\\n\' | tr -s \' \')"')
    return '\n'.join(lines) + '\n'


def caller_after(prefix, items, needs='call', cond=None, job='after'):
    c = f'    if: {cond}\n' if cond else ''
    return f"""  {job}:
    needs: {needs}
{c}    runs-on: ubuntu-latest
    steps:
""" + pr(prefix, items)


# c01: every job of the callee is skipped
FILES['_c01.yml'] = """on:
  workflow_call:
    outputs:
      o:
        value: x-${{ jobs.a.outputs.x }}
jobs:
  a:
    if: false
    runs-on: ubuntu-latest
    outputs:
      x: ax
    steps:
      - run: echo hi
"""
FILES['c01.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c01.yml
  after:
    needs: call
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c01_after=ran"
""" + caller_after('c01', [('res', 'needs.call.result'), ('o', 'toJSON(needs.call.outputs.o)')],
                   cond='always()', job='alw')

# c02: callee job with continue-on-error fails; a callee job needs it
FILES['_c02.yml'] = """on:
  workflow_call:
    outputs:
      fx:
        value: ${{ jobs.f.outputs.x }}
      fr:
        value: ${{ jobs.f.result }}
      gr:
        value: ${{ jobs.g.result }}
jobs:
  f:
    runs-on: ubuntu-latest
    continue-on-error: true
    outputs:
      x: ${{ steps.s.outputs.x }}
    steps:
      - id: s
        run: echo "x=fx" >> "$GITHUB_OUTPUT"
      - run: exit 3
  g:
    needs: f
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c02_gneeds=${{ needs.f.result }}"
"""
FILES['c02.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c02.yml
""" + caller_after('c02', [('res', 'needs.call.result'), ('fx', 'toJSON(needs.call.outputs.fx)'),
                          ('fr', 'toJSON(needs.call.outputs.fr)'), ('gr', 'toJSON(needs.call.outputs.gr)')],
                   cond='always()')

# c05: falsy with: values against defaults, block scalars, toJSON(inputs)
FILES['_c05.yml'] = """on:
  workflow_call:
    inputs:
      s: {type: string, default: dflt}
      b: {type: boolean, default: true}
      n: {type: number, default: 7}
      e: {type: string, default: x}
      bn: {type: boolean, default: true}
      nz: {type: number, default: 5}
      ml: {type: string}
      fo: {type: string}
      sp: {type: string}
      un_s: {type: string}
      un_b: {type: boolean}
      un_n: {type: number}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c05', [(k, f'toJSON(inputs.{k})') for k in
                 ['s', 'b', 'n', 'e', 'bn', 'nz', 'ml', 'fo', 'sp', 'un_s', 'un_b', 'un_n']] +
         [('all', 'toJSON(inputs)'), ('bfalse', 'inputs.b == false'), ('nzero', 'inputs.n == 0'),
          ('sempty', "inputs.s == ''"), ('ifb', "inputs.b && 'T' || 'F'"), ('ifbn', "inputs.bn && 'T' || 'F'")])
FILES['c05.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c05.yml
    with:
      s: ''
      b: false
      n: 0
      e: ${{ '' }}
      bn: ${{ false }}
      nz: ${{ 0 }}
      ml: |
        a
        b
      fo: >-
        one
        two
      sp: "  x  "
"""

# c06: required string input given ''
FILES['_c06.yml'] = """on:
  workflow_call:
    inputs:
      r: {type: string, required: true}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c06', [('r', 'toJSON(inputs.r)')])
FILES['c06.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c06.yml
    with:
      r: ''
"""

# c07: required string input given '' at run time (needs output that is not set)
FILES['_c07.yml'] = FILES['_c06.yml'].replace('c06', 'c07')
FILES['c07.yml'] = """on: push
jobs:
  pre:
    runs-on: ubuntu-latest
    outputs:
      none: ${{ steps.s.outputs.none }}
    steps:
      - id: s
        run: echo "other=1" >> "$GITHUB_OUTPUT"
  call:
    needs: pre
    uses: ./.github/workflows/_c07.yml
    with:
      r: ${{ needs.pre.outputs.none }}
"""

# c08: required secret given ''
FILES['_c08.yml'] = """on:
  workflow_call:
    secrets:
      tok:
        required: true
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          T: ${{ secrets.tok }}
        run: |
          echo "DIFF::c08_len=${#T}"
          echo "DIFF::c08_empty=${{ secrets.tok == '' }}"
"""
FILES['c08.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c08.yml
    secrets:
      tok: ''
"""

# c09: required secret mapped from an unset repo secret
FILES['_c09.yml'] = FILES['_c08.yml'].replace('c08', 'c09')
FILES['c09.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c09.yml
    secrets:
      tok: ${{ secrets.VH_NOPE_UNSET }}
"""

# c10: secret names that differ in case
FILES['_c10.yml'] = """on:
  workflow_call:
    secrets:
      tok:
        required: true
      Other:
        required: false
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          T: ${{ secrets.tok }}
          O: ${{ secrets.Other }}
          O2: ${{ secrets.OTHER }}
        run: |
          echo "DIFF::c10_tlen=${#T}"
          echo "DIFF::c10_olen=${#O}"
          echo "DIFF::c10_o2len=${#O2}"
          echo "DIFF::c10_t1=${{ secrets.tok != '' }}"
          echo "DIFF::c10_t2=${{ secrets.TOK != '' }}"
          echo "DIFF::c10_t3=${{ secrets['Tok'] != '' }}"
          echo "DIFF::c10_o1=${{ secrets.other != '' }}"
"""
FILES['c10.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c10.yml
    secrets:
      TOK: lit-val-1
      other: lit-22
"""

# c11: string workflow outputs: multi-line, blanks, CR, JSON, dash job id, inputs in a job output
FILES['_c11.yml'] = """on:
  workflow_call:
    inputs:
      s: {type: string}
    outputs:
      ml:
        value: ${{ jobs.a.outputs.ml }}
      tr:
        value: ${{ jobs.a.outputs.tr }}
      cr:
        value: ${{ jobs.a.outputs.cr }}
      js:
        value: ${{ jobs.a.outputs.js }}
      jsa:
        value: ${{ fromJSON(jobs.a.outputs.js).a[1] }}
      mix:
        value: pre ${{ jobs.a.outputs.tr }} post
      lit:
        value: plain
      emp:
        value: ${{ jobs.a.outputs.empty }}
      Up:
        value: up
      dash:
        value: ${{ jobs.b-c.outputs.y }}
      io:
        value: ${{ jobs.a.outputs.io }}
      mlmix:
        value: |
          L1 ${{ jobs.a.outputs.tr }}
          L2
jobs:
  a:
    runs-on: ubuntu-latest
    outputs:
      ml: ${{ steps.s.outputs.ml }}
      tr: ${{ steps.s.outputs.tr }}
      cr: ${{ steps.s.outputs.cr }}
      js: ${{ steps.s.outputs.js }}
      empty: ${{ steps.s.outputs.empty }}
      io: io-${{ inputs.s }}
    steps:
      - id: s
        shell: bash
        run: |
          {
            echo "ml<<EOF"; printf 'l1\\nl2\\n\\n'; echo "EOF"
            echo "tr=  pad  "
            printf 'cr=a\\r\\n'
            echo 'js={"a":[1,2],"q":"x \\"y\\"","n":null}'
            echo "empty="
          } >> "$GITHUB_OUTPUT"
  b-c:
    runs-on: ubuntu-latest
    outputs:
      y: why
    steps:
      - run: echo ok
"""
FILES['c11.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c11.yml
    with:
      s: sv
""" + caller_after('c11', [(k, f'toJSON(needs.call.outputs.{k})') for k in
                          ['ml', 'tr', 'cr', 'js', 'jsa', 'mix', 'lit', 'emp', 'up', 'Up', 'dash', 'io', 'mlmix', 'nope']]
                   + [('all', 'toJSON(needs.call.outputs)'), ('q', 'fromJSON(needs.call.outputs.js).q')])

# c12: typed workflow output values
FILES['_c12.yml'] = """on:
  workflow_call:
    outputs:
      t:
        value: ${{ 1 == 1 }}
      f:
        value: ${{ false }}
      num:
        value: ${{ 1.50 }}
      big:
        value: ${{ 12345678901234567890 }}
      nul:
        value: ${{ null }}
      jsobj:
        value: ${{ fromJSON('{"k":1}') }}
      arr:
        value: ${{ fromJSON('[1,"a"]') }}
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""
FILES['c12.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c12.yml
""" + caller_after('c12', [(k, f'toJSON(needs.call.outputs.{k})') for k in
                          ['t', 'f', 'num', 'big', 'nul', 'jsobj', 'arr']]
                   + [('all', 'toJSON(needs.call.outputs)'), ('teq', "needs.call.outputs.t == 'true'"),
                      ('teqb', 'needs.call.outputs.t == true'), ('feqb', 'needs.call.outputs.f == false'),
                      ('numeq', 'needs.call.outputs.num == 1.5'), ('nuleq', "needs.call.outputs.nul == ''"),
                      ('nott', "!needs.call.outputs.f")])

# c13: number inputs given odd literals
NUMS13 = [('n1', '010'), ('n2', '12345678901234567890'), ('n3', '0.1'), ('n4', '1.0e2'),
          ('n5', '100000000000000000000000'), ('n6', '3.14159265358979323846'),
          ('n8', '0.30000000000000004'), ('n9', '1E3'), ('n10', '-010'), ('n11', '1.0')]
FILES['_c13.yml'] = """on:
  workflow_call:
    inputs:
""" + ''.join(f'      {k}: {{type: number}}\n' for k, _ in NUMS13) + """jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c13', [(f'{k}j', f'toJSON(inputs.{k})') for k, _ in NUMS13] +
         [(f'{k}r', f'format(\'{{0}}\', inputs.{k})') for k, _ in NUMS13] +
         [('n1eq10', 'inputs.n1 == 10'), ('n1eq8', 'inputs.n1 == 8')])
FILES['c13.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c13.yml
    with:
""" + ''.join(f'      {k}: {v}\n' for k, v in NUMS13)

# c14: number input defaults with odd literals
NUMS14 = [('d1', '010'), ('d2', '1.50'), ('d3', '12345678901234567890'), ('d4', '0.1'), ('d5', '1E3'),
          ('d6', '100000000000000000000000'), ('d7', '-010'), ('d8', '1.0')]
FILES['_c14.yml'] = """on:
  workflow_call:
    inputs:
""" + ''.join(f'      {k}: {{type: number, default: {v}}}\n' for k, v in NUMS14) + """jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c14', [(f'{k}j', f'toJSON(inputs.{k})') for k, _ in NUMS14] +
         [(f'{k}r', f'format(\'{{0}}\', inputs.{k})') for k, _ in NUMS14])
FILES['c14.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c14.yml
"""

# c15: boolean input given YAML True
FILES['_c15.yml'] = """on:
  workflow_call:
    inputs:
      b: {type: boolean}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c15', [('b', 'toJSON(inputs.b)')])
FILES['c15.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c15.yml
    with:
      b: True
"""

# c17: string input defaults that are not strings
FILES['_c17.yml'] = """on:
  workflow_call:
    inputs:
      s1: {type: string, default: 5}
      s2: {type: string, default: true}
      s3: {type: string, default: 1.50}
      s4: {type: string, default: 010}
      s5: {type: string, default: ~}
      s6: {type: string, default: 0x1F}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c17', [(f's{i}', f'toJSON(inputs.s{i})') for i in range(1, 7)])
FILES['c17.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c17.yml
"""

# c18: callee job ids equal to caller job ids; the caller job fails
FILES['_c18.yml'] = """on:
  workflow_call:
    outputs:
      bo:
        value: ${{ jobs.build.outputs.v }}
jobs:
  build:
    runs-on: ubuntu-latest
    outputs:
      v: inner
    steps:
      - run: echo "DIFF::c18_innerbuild=ran"
  deploy:
    needs: build
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::c18_deployneeds=${{ needs.build.result }}"
          echo "DIFF::c18_deployv=${{ needs.build.outputs.v }}"
"""
FILES['c18.yml'] = """on: push
jobs:
  build:
    runs-on: ubuntu-latest
    outputs:
      v: outer
    steps:
      - run: exit 1
  call:
    uses: ./.github/workflows/_c18.yml
  after:
    needs: call
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c18_after=${{ needs.call.outputs.bo }}"
  fin:
    needs: [build, call]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c18_fin=${{ needs.build.result }}-${{ needs.call.result }}-${{ needs.build.outputs.v }}"
"""

# c19: calling job id with upper case and dash, needs in lower case
FILES['_c19.yml'] = """on:
  workflow_call:
    outputs:
      o:
        value: ${{ jobs.a.outputs.x }}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs:
      x: ax
    steps:
      - run: echo ok
"""
FILES['c19.yml'] = """on: push
jobs:
  Call-Me:
    uses: ./.github/workflows/_c19.yml
  after:
    needs: call-me
    runs-on: ubuntu-latest
    steps:
      - run: |
          echo "DIFF::c19_lo=${{ needs.call-me.outputs.o }}"
          echo "DIFF::c19_up=${{ needs.Call-Me.outputs.o }}"
          echo "DIFF::c19_res=${{ needs.CALL-ME.result }}"
"""

# c20: caller + 5 levels, an output passed up through every level
LV = ['a', 'b', 'c', 'd', 'e']
for i, l in enumerate(LV):
    if i < len(LV) - 1:
        nxt = LV[i + 1]
        FILES[f'_c20{l}.yml'] = f"""on:
  workflow_call:
    inputs:
      chain: {{type: string}}
    outputs:
      o:
        value: {l}-${{{{ jobs.n.outputs.o }}}}
jobs:
  n:
    uses: ./.github/workflows/_c20{nxt}.yml
    with:
      chain: ${{{{ inputs.chain }}}}-{l}
"""
    else:
        FILES[f'_c20{l}.yml'] = f"""on:
  workflow_call:
    inputs:
      chain: {{type: string}}
    outputs:
      o:
        value: ${{{{ jobs.leaf.outputs.o }}}}
jobs:
  leaf:
    runs-on: ubuntu-latest
    outputs:
      o: leaf-${{{{ inputs.chain }}}}
    steps:
      - run: |
          echo "DIFF::c20_chain=${{{{ inputs.chain }}}}"
          echo "DIFF::c20_job=${{{{ github.job }}}}"
"""
FILES['c20.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c20a.yml
    with:
      chain: top
""" + caller_after('c20', [('o', 'toJSON(needs.call.outputs.o)'), ('undecl', 'toJSON(needs.call.outputs.undeclared)'),
                          ('res', 'needs.call.result')])

# c21: workflow output value that fails to evaluate
FILES['_c21.yml'] = """on:
  workflow_call:
    outputs:
      bad:
        value: ${{ fromJSON(jobs.a.outputs.x) }}
      good:
        value: ${{ jobs.a.outputs.x }}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs:
      x: notjson
    steps:
      - run: echo ok
"""
FILES['c21.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c21.yml
""" + caller_after('c21', [('res', 'needs.call.result'), ('good', 'toJSON(needs.call.outputs.good)')],
                   cond='always()')

# c22: GITHUB_TOKEN in the secrets: mapping of a call
FILES['_c22.yml'] = """on:
  workflow_call:
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c22_ran=yes"
"""
FILES['c22.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c22.yml
    secrets:
      GITHUB_TOKEN: dummy-value
"""

# c23: callee declares a secret named GITHUB_TOKEN
FILES['_c23.yml'] = """on:
  workflow_call:
    secrets:
      GITHUB_TOKEN:
        required: false
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c23_ran=yes"
"""
FILES['c23.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c23.yml
"""

# c28: callee job needs a job id that exists only in the caller
FILES['_c28.yml'] = """on:
  workflow_call:
jobs:
  x:
    needs: pre
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c28_x=${{ needs.pre.result }}"
"""
FILES['c28.yml'] = """on: push
jobs:
  pre:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c28_pre=ran"
  call:
    needs: pre
    uses: ./.github/workflows/_c28.yml
"""

# c40: required boolean given false, required number given 0
FILES['_c40.yml'] = """on:
  workflow_call:
    inputs:
      b: {type: boolean, required: true}
      n: {type: number, required: true}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
""" + pr('c40', [('b', 'toJSON(inputs.b)'), ('n', 'toJSON(inputs.n)')])
FILES['c40.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c40.yml
    with:
      b: false
      n: 0
"""

# ---- vh-fuzz2 cases ----
# c12a-d: c12 split (one typed workflow output kind per file)
C12 = {'a': [('t', '${{ 1 == 1 }}'), ('f', '${{ false }}'), ('num', '${{ 1.50 }}'), ('big', '${{ 12345678901234567890 }}')],
       'b': [('nul', '${{ null }}')],
       'c': [('jsobj', """${{ fromJSON('{"k":1}') }}""")],
       'd': [('arr', """${{ fromJSON('[1,"a"]') }}""")]}
for s, outs in C12.items():
    FILES[f'_c12{s}.yml'] = """on:
  workflow_call:
    outputs:
""" + ''.join(f'      {k}:\n        value: {v}\n' for k, v in outs) + """      plain:
        value: p
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""
    FILES[f'c12{s}.yml'] = f"""on: push
jobs:
  call:
    uses: ./.github/workflows/_c12{s}.yml
""" + caller_after(f'c12{s}', [(k, f'toJSON(needs.call.outputs.{k})') for k, _ in outs] +
                   [('all', 'toJSON(needs.call.outputs)'), ('res', 'needs.call.result')], cond='always()')

# c23b/c23c: reserved-looking secret names declared by the callee
for s, nm in (('b', 'github_token'), ('c', 'GITHUB_X')):
    FILES[f'_c23{s}.yml'] = FILES['_c23.yml'].replace('GITHUB_TOKEN', nm).replace('c23_', f'c23{s}_')
    FILES[f'c23{s}.yml'] = FILES['c23.yml'].replace('_c23.yml', f'_c23{s}.yml')
# c23d: reserved name as an input
FILES['_c23d.yml'] = """on:
  workflow_call:
    inputs:
      GITHUB_TOKEN: {type: string, default: d}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c23d_ran=${{ inputs.GITHUB_TOKEN }}"
"""
FILES['c23d.yml'] = FILES['c23.yml'].replace('_c23.yml', '_c23d.yml')

# c44: jobs references in workflow_call output values (rewrite edge cases)
FILES['_c44.yml'] = """on:
  workflow_call:
    outputs:
      lit:
        value: ${{ format('jobs.a ''{0}''', jobs.a.outputs.x) }}
      idx:
        value: ${{ jobs.a.outputs['x'] }}
      idx2:
        value: ${{ jobs['a']['outputs']['x'] }}
      comp:
        value: ${{ jobs[format('{0}', 'a')].outputs.x }}
      two:
        value: ${{ jobs.a.outputs.x }}+${{ jobs.b.outputs.y }}
      star:
        value: ${{ contains(jobs.*.result, 'success') }}
      brace:
        value: ${{ format('}}{0}', jobs.a.outputs.x) }}
      whole:
        value: ${{ jobs.a.result }}/${{ toJSON(jobs.b.outputs) }}
      txt:
        value: jobs.a.outputs.x
      sp:
        value: ${{jobs.a.outputs.x}}
jobs:
  a:
    runs-on: ubuntu-latest
    outputs:
      x: ax
    steps:
      - run: echo ok
  b:
    runs-on: ubuntu-latest
    outputs:
      y: by
    steps:
      - run: echo ok
"""
FILES['c44.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c44.yml
""" + caller_after('c44', [(k, f'toJSON(needs.call.outputs.{k})') for k in
                          ['lit', 'idx', 'idx2', 'comp', 'two', 'star', 'brace', 'whole', 'txt', 'sp']])

# c45: secrets: inherit with repo secret VH_TOK (dummy): case of the declared name, undeclared repo secret
FILES['_c45.yml'] = """on:
  workflow_call:
    secrets:
      vh_tok:
        required: true
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          A: ${{ secrets.vh_tok }}
          B: ${{ secrets.VH_TOK }}
          C: ${{ secrets.VH_TOK2 }}
        run: |
          echo "DIFF::c45_a=${#A}"
          echo "DIFF::c45_b=${#B}"
          echo "DIFF::c45_c=${#C}"
"""
FILES['c45.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c45.yml
    secrets: inherit
"""
# c46: explicit mapping of a repo secret into a nested call through two levels with a case change
FILES['_c46.yml'] = """on:
  workflow_call:
    secrets:
      Mid:
        required: true
jobs:
  n:
    uses: ./.github/workflows/_c46b.yml
    secrets:
      LEAF: ${{ secrets.mid }}
"""
FILES['_c46b.yml'] = """on:
  workflow_call:
    secrets:
      leaf:
        required: true
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        env:
          L: ${{ secrets.Leaf }}
        run: echo "DIFF::c46_len=${#L}"
"""
FILES['c46.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c46.yml
    secrets:
      MID: lit-mid-val
"""

# ---- vh-fuzz3 cases: a nested call seen by sibling jobs of the middle workflow ----
def nested(case, leaf_if='', leaf_fail=False):
    li = f'    if: {leaf_if}\n' if leaf_if else ''
    lf = '      - run: exit 4\n' if leaf_fail else ''
    FILES[f'_{case}b.yml'] = f"""on:
  workflow_call:
    inputs:
      v: {{type: string}}
    outputs:
      o:
        value: leafout-${{{{ jobs.n.outputs.o }}}}
jobs:
  n:
{li}    runs-on: ubuntu-latest
    outputs:
      o: ${{{{ inputs.v }}}}
    steps:
      - run: echo "DIFF::{case}_leaf=${{{{ github.job }}}}"
{lf}"""
    FILES[f'_{case}.yml'] = f"""on:
  workflow_call:
    outputs:
      mo:
        value: ${{{{ jobs.s.outputs.r }}}}
      no:
        value: ${{{{ jobs.n.outputs.o }}}}
      nr:
        value: ${{{{ jobs.n.result }}}}
jobs:
  n:
    uses: ./.github/workflows/_{case}b.yml
    with:
      v: vv
  s:
    needs: n
    runs-on: ubuntu-latest
    outputs:
      r: ${{{{ needs.n.result }}}}
    steps:
      - run: echo "DIFF::{case}_s=${{{{ needs.n.result }}}}/${{{{ needs.n.outputs.o }}}}"
  sa:
    needs: n
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::{case}_sa=${{{{ needs.n.result }}}}/${{{{ needs.n.outputs.o }}}}"
"""
    FILES[f'{case}.yml'] = f"""on: push
jobs:
  call:
    uses: ./.github/workflows/_{case}.yml
""" + caller_after(case, [('res', 'needs.call.result'), ('all', 'toJSON(needs.call.outputs)')], cond='always()')


nested('c50')
nested('c51', leaf_if='false')
nested('c52', leaf_fail=True)

# c53: a later caller job takes its matrix and runs-on from call outputs
FILES['_c53.yml'] = """on:
  workflow_call:
    outputs:
      list:
        value: ${{ jobs.g.outputs.list }}
      os:
        value: ${{ jobs.g.outputs.os }}
jobs:
  g:
    runs-on: ubuntu-latest
    outputs:
      list: ${{ steps.s.outputs.list }}
      os: ubuntu-latest
    steps:
      - id: s
        run: echo 'list=["x","y"]' >> "$GITHUB_OUTPUT"
"""
FILES['c53.yml'] = """on: push
jobs:
  call:
    uses: ./.github/workflows/_c53.yml
  m:
    needs: call
    strategy:
      matrix:
        v: ${{ fromJSON(needs.call.outputs.list) }}
    runs-on: ${{ needs.call.outputs.os }}
    steps:
      - run: echo "DIFF::c53_m_${{ matrix.v }}=${{ strategy.job-total }}"
"""

SETS = {'vh-fuzz3': ['c50', 'c51', 'c52', 'c53'],
        'vh-fuzz2': ['c11', 'c12a', 'c12b', 'c12c', 'c12d', 'c13', 'c23b', 'c23c', 'c23d', 'c44', 'c45', 'c46']}


def keep(f):
    if NAME not in SETS:
        return True
    base = f.lstrip('_').split('.')[0]
    return any(base == c or (f.startswith('_') and base.startswith(c) and base[len(c):] in ('', 'b')) for c in SETS[NAME])


if __name__ == '__main__':
    FILES = {f: t for f, t in FILES.items() if keep(f)}
    d = os.path.join(ROOT, 'fixtures', NAME)
    shutil.rmtree(d, ignore_errors=True)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    for f, t in FILES.items():
        with open(os.path.join(wd, f), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(t)
    with open(os.path.join(d, 'README.md'), 'w', newline='\n') as fh:
        fh.write('VH local reusable workflow cases (findings/vh_gen.py).\n')
    if NAME == 'vh-fuzz2':
        # lci side of c45 (GitHub uses repo secrets VH_TOK, VH_TOK2 with the same dummy values)
        with open(os.path.join(d, '.lci.yml'), 'w', newline='\n') as fh:
            fh.write('secret_file: vh.env\n')
        with open(os.path.join(d, 'vh.env'), 'w', newline='\n') as fh:
            fh.write('VH_TOK=dummy-vh-1\nVH_TOK2=dummy-vh-22\n')
    print(len(FILES), 'files in', d)
