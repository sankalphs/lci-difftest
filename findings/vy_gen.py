"""VY: YAML parsing fuzz cases (one workflow file per case, runs-on: ubuntu-latest).

  python findings/vy_gen.py <fixture> [group...]

Groups: s (structural aliases), t (scalar style in typed fields), u (offset rewrites),
m (<< keys), d (document edges), f (action.yml and callee readers).
Markers: a python step prints DIFF::<job>.<VY_*>=<json of the value>.
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PR = """      - shell: python
        run: |
          import os, json
          for k in sorted(os.environ):
            if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""
APR = """    - shell: python
      run: |
        import os, json
        for k in sorted(os.environ):
          if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""

SHOW = """name: show
inputs:
  x: {description: x}
  y: {description: y}
  z: {description: z}
  "<<": {description: lt}
runs:
  using: composite
  steps:
    - shell: python
      env:
        VY_IX: ${{ inputs.x }}
        VY_IY: ${{ inputs.y }}
        VY_IZ: ${{ inputs.z }}
        VY_ILT: ${{ inputs['<<'] }}
      run: |
        import os, json
        for k in sorted(os.environ):
          if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""


def head(cid):
    return f"name: {cid}\non: push\njobs:\n"


def job(jid, extra='', steps=PR):
    return f"  {jid}:\n    runs-on: ubuntu-latest\n{extra}    steps:\n{steps}"


C = {}   # id -> text (str) or bytes
A = {}   # action dir -> action.yml text/bytes
W = {}   # callee file -> text/bytes

# ---------- s: structural aliases ----------
C['s01-steps-alias'] = head('s01') + """  a:
    runs-on: ubuntu-latest
    env: {VY_V: 0x10}
    steps: &s
""" + PR + """  b:
    runs-on: ubuntu-latest
    env: {VY_V: 1.50}
    steps: *s
"""
C['s02-env-alias-map'] = head('s02') + job('a', "    env: &e {VY_A: 0x10, VY_B: True, VY_C: \"q\", VY_D: 1e3}\n") + \
    job('b', "    env: *e\n")
C['s03-with-alias-map'] = head('s03') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/show
        with: &w {x: 0x10, y: True, z: 1.50}
  b:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/show
        with: *w
"""
C['s04-job-alias'] = head('s04') + "  a: &a\n    runs-on: ubuntu-latest\n    env: {VY_J: 0x10}\n    steps:\n" + PR + "  b: *a\n"
C['s05-matrix-map-as-env'] = head('s05') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        cfg: [&m {VY_P: 0x10, VY_Q: 1.50, VY_R: True, VY_S: 1e3}]
    env: *m
    steps:
""" + PR
C['s06-matrix-map-as-with'] = head('s06') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        cfg: [&m {x: 0x10, y: TRUE, z: .5}]
    steps:
      - uses: ./.github/actions/show
        with: *m
"""
C['s07-include-map-as-env'] = head('s07') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        include: [&inc {VY_I: 0x10, VY_K: 0o17}]
    env: *inc
    steps:
""" + PR
C['s08-wf-env-map-as-step-env'] = "name: s08\non: push\nenv: &g {VY_G: 0x10, VY_H: 1.50}\njobs:\n" + \
    "  a:\n    runs-on: ubuntu-latest\n    steps:\n" + PR.replace("      - shell: python\n", "      - shell: python\n        env: *g\n", 1)
C['s09-step-alias-twice'] = head('s09') + """  a:
    runs-on: ubuntu-latest
    steps:
      - &st {shell: bash, run: 'echo "DIFF::s09$GITHUB_ACTION=1"'}
      - *st
"""
C['s10-step-alias-dup-id'] = head('s10') + """  a:
    runs-on: ubuntu-latest
    steps:
      - &st {id: one, shell: bash, run: 'echo "DIFF::s10$GITHUB_ACTION=1"'}
      - *st
"""
C['s11-outputs-alias'] = head('s11') + """  a:
    runs-on: ubuntu-latest
    outputs: &o {o1: 0x10, o2: 1.50}
    steps: [{run: echo a}]
  b:
    runs-on: ubuntu-latest
    outputs: *o
    steps: [{run: echo b}]
  c:
    needs: [a, b]
    runs-on: ubuntu-latest
    env:
      VY_A1: ${{ needs.a.outputs.o1 }}
      VY_A2: ${{ needs.a.outputs.o2 }}
      VY_B1: ${{ needs.b.outputs.o1 }}
      VY_B2: ${{ needs.b.outputs.o2 }}
    steps:
""" + PR
C['s12-strategy-alias'] = head('s12') + """  a:
    runs-on: ubuntu-latest
    strategy: &st {matrix: {v: [0x10]}}
    env: {VY_V: '${{ matrix.v }}'}
    steps:
""" + PR + """  b:
    runs-on: ubuntu-latest
    strategy: *st
    env: {VY_V: '${{ matrix.v }}'}
    steps:
""" + PR
C['s13-matrix-seq-alias-env'] = head('s13') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        cfg: [{e: &m {VY_P: 0x10, VY_Q: -0.0}}]
    steps:
      - shell: python
        env: *m
        run: |
          import os, json
          for k in sorted(os.environ):
            if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""
C['s14-matrix-map-as-outputs'] = head('s14') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        cfg: [&m {o1: 0x10, o2: 1.50}]
    outputs: *m
    steps: [{run: echo a}]
  c:
    needs: a
    runs-on: ubuntu-latest
    env:
      VY_O1: ${{ needs.a.outputs.o1 }}
      VY_O2: ${{ needs.a.outputs.o2 }}
    steps:
""" + PR

# ---------- t: scalar style in typed fields ----------
def tjob(extra='', step_extra='', cid='t'):
    return head(cid) + job('a', extra, PR.replace("      - shell: python\n", "      - shell: python\n" + step_extra, 1))


C['t01-timeout-sq'] = tjob("    timeout-minutes: '5'\n    env: {VY_T: x}\n")
C['t02-timeout-dq'] = tjob('    timeout-minutes: "5"\n    env: {VY_T: x}\n')
C['t03-timeout-literal'] = tjob("    timeout-minutes: |\n      5\n    env: {VY_T: x}\n")
C['t04-timeout-folded-strip'] = tjob("    timeout-minutes: >-\n      5\n    env: {VY_T: x}\n")
C['t05-step-timeout-sq'] = tjob("    env: {VY_T: x}\n", "        timeout-minutes: '5'\n")
C['t06-coe-sq-true'] = tjob("    continue-on-error: 'true'\n    env: {VY_T: x}\n")
C['t07-step-coe-dq-false'] = tjob("    env: {VY_T: x}\n", '        continue-on-error: "false"\n')
C['t08-failfast-sq'] = tjob("    strategy: {fail-fast: 'false', matrix: {v: [1]}}\n    env: {VY_T: x}\n")
C['t09-maxparallel-sq'] = tjob("    strategy: {max-parallel: '2', matrix: {v: [1]}}\n    env: {VY_T: x}\n")
C['t10-cancel-sq'] = tjob("    concurrency: {group: vy-t10-${{ github.sha }}, cancel-in-progress: 'true'}\n    env: {VY_T: x}\n")
C['t11-shell-literal'] = head('t11') + """  a:
    runs-on: ubuntu-latest
    steps:
      - shell: |
          bash
        run: echo "DIFF::t11=ran"
"""
C['t12-id-literal'] = head('t12') + """  a:
    runs-on: ubuntu-latest
    steps:
      - id: |
          sid
        run: echo "DIFF::t12=ran"
"""
C['t13-needs-literal'] = head('t13') + """  a:
    runs-on: ubuntu-latest
    steps: [{run: echo a}]
  b:
    needs: |
      a
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::t13=ran"
"""
C['t14-uses-literal'] = head('t14') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: |
          ./.github/actions/show
        with: {x: a}
"""
C['t15-run-typed-plain'] = head('t15') + """  a:
    runs-on: ubuntu-latest
    steps:
      - shell: sed s/^/DIFF::t15a=/ {0}
        run: 0x10
      - shell: sed s/^/DIFF::t15b=/ {0}
        run: 1e3
      - shell: sed s/^/DIFF::t15c=/ {0}
        run: True
      - shell: sed s/^/DIFF::t15d=/ {0}
        run: -0.0
"""
C['t16-timeout-hex-plain'] = tjob("    timeout-minutes: 0x5\n    env: {VY_T: x}\n", "        timeout-minutes: 1e1\n")
C['t17-coe-literal-true'] = tjob("    continue-on-error: |\n      true\n    env: {VY_T: x}\n")
C['t18-workdir-literal'] = head('t18') + """  a:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p sub
      - working-directory: |
          sub
        run: echo "DIFF::t18=$(basename "$PWD")"
"""
C['t19-step-if-literal-false'] = head('t19') + """  a:
    runs-on: ubuntu-latest
    steps:
      - if: |
          ${{ false }}
        run: echo "DIFF::t19=ran"
      - run: echo "DIFF::t19end=1"
"""
C['t20-job-if-literal-false'] = head('t20') + """  a:
    if: |
      ${{ false }}
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::t20=ran"
  b:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::t20b=1"
"""
C['t21-step-if-folded-keep'] = head('t21') + """  a:
    runs-on: ubuntu-latest
    steps:
      - if: >+
          ${{ false }}

        run: echo "DIFF::t21=ran"
      - run: echo "DIFF::t21end=1"
"""
C['t22-step-name-typed'] = head('t22') + """  a:
    runs-on: ubuntu-latest
    steps:
      - name: 0x10
        run: echo "DIFF::t22=1"
"""
C['t23-coe-dq-expr-true'] = tjob('    continue-on-error: "${{ true }}"\n    env: {VY_T: x}\n')

# ---------- u: offset rewrites ----------
C['u01-anchor-comment-nextline'] = head('u01') + job('a', "    env:\n      VY_A: &a # comment\n        0x10\n      VY_B: *a\n")
C['u02-anchor-comment-nextline-key'] = head('u02') + job('a', "    env:\n      VY_A: &a   # c\n        1.50\n      VY_C: 0x20\n")
C['u03-anchor-comment-with'] = head('u03') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/show
        with:
          x: &x # comment
            0x10
          y: *x
"""
C['u04-ls-in-comment'] = (head('u04') + job('a', "    env:\n      # a\u2028b\n      VY_A: 0x10\n      VY_B: 1.50\n")).encode()
C['u05-nel-in-comment'] = (head('u05') + job('a', "    env:\n      # a\u0085b\n      VY_A: 0x10\n      VY_B: 1.50\n")).encode()
C['u06-ps-in-comment'] = (head('u06') + job('a', "    env:\n      # a\u2029b\n      VY_A: 0x10\n      VY_B: 1.50\n")).encode()
C['u07-ls-escape-dq-flow'] = head('u07') + job('a', '    env: {VY_X: "a\\u2028b", VY_A: 0x10, VY_B: 1.50}\n')
C['u08-astral-flow'] = head('u08') + job('a', '    env: {VY_X: "\U0001F600\U0001F600\U0001F600", VY_A: 0x10, VY_B: 1.50}\n')
C['u09-explicit-key'] = head('u09') + job('a', "    env:\n      ? VY_A\n      : 0x10\n      ? VY_B\n      : 1.50\n")
C['u10-tab-separator'] = head('u10') + job('a', "    env:\n      VY_A:\t0x10\n      VY_B: \t1.50\n")
C['u11-two-on-line'] = head('u11') + job('a', "    env: {VY_A: 0x10, VY_B: 0x20, VY_C: 1e3, VY_D: TRUE}\n")
C['u12-anchor-nextline-control'] = head('u12') + job('a', "    env:\n      VY_A: &a\n        0x10\n      VY_B: *a\n")
C['u13-ls-in-sq-above'] = (head('u13') + job('a', "    env:\n      VY_X: 'a\u2028b'\n      VY_A: 0x10\n")).encode()
C['u14-astral-key-flow'] = head('u14') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/show
        with: {z: "\U0001F600\u00e9\U0001F600", x: 0x10, y: 1.50}
"""
C['u15-tag-comment-nextline'] = head('u15') + job('a', "    env:\n      VY_A: &a !!int # c\n        0x10\n      VY_B: *a\n")

# ---------- m: << outside env and matrix ----------
C['m01-with-lt'] = head('m01') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/show
        with:
          x: one
          <<: two
"""
C['m02-outputs-lt'] = head('m02') + """  a:
    runs-on: ubuntu-latest
    outputs:
      <<: lt
      o: plain
    steps: [{run: echo a}]
  b:
    needs: a
    runs-on: ubuntu-latest
    env:
      VY_LT: ${{ needs.a.outputs['<<'] }}
      VY_O: ${{ needs.a.outputs.o }}
    steps:
""" + PR
C['m03-call-with-lt'] = head('m03') + """  a:
    uses: ./.github/workflows/_m03.yml
    with:
      x: one
      <<: two
"""
W['_m03.yml'] = """on:
  workflow_call:
    inputs:
      x: {type: string}
      "<<": {type: string}
jobs:
  c:
    runs-on: ubuntu-latest
    env:
      VY_X: ${{ inputs.x }}
      VY_LT: ${{ inputs['<<'] }}
    steps:
""" + PR
C['m04-step-env-lt'] = head('m04') + job('a', '', PR.replace("      - shell: python\n", "      - shell: python\n        env:\n          VY_A: a\n          <<: b\n", 1))
C['m05-action-env-lt'] = head('m05') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/m05
"""
A['m05'] = """name: m05
runs:
  using: composite
  steps:
    - shell: bash
      env:
        VY_A: a
        <<: b
      run: echo "DIFF::m05=$VY_A"
"""
C['m07-defaults-lt'] = head('m07') + job('a', "    env: {VY_A: a}\n    defaults:\n      run:\n        shell: bash\n        <<: x\n")

# ---------- d: document edges ----------
C['d01-empty-first-doc'] = "---\n---\n" + head('d01') + job('a', "    env: {VY_A: 0x10}\n")
C['d02-invalid-later-doc'] = head('d02') + job('a', "    env: {VY_A: 0x10}\n") + "---\nfoo: [unclosed\n"
C['d03-docend-then-garbage'] = head('d03') + job('a', "    env: {VY_A: 0x10}\n") + "...\n# only a comment\n"
C['d04-later-scalar-doc'] = head('d04') + job('a', "    env: {VY_A: 0x10}\n") + "--- hello\n"
C['d05-comment-first-doc'] = "# c\n---\n# c2\n---\n" + head('d05') + job('a', "    env: {VY_A: 0x10}\n")
C['d06-later-dup-key-doc'] = head('d06') + job('a', "    env: {VY_A: 0x10}\n") + "---\na: 1\na: 2\n"
C['d07-later-undefined-alias'] = head('d07') + job('a', "    env: {VY_A: 0x10}\n") + "---\na: *nope\n"
C['d08-alias-across-docs'] = head('d08') + job('a', "    env: {VY_A: &h 0x10}\n") + "---\ny: *h\n"

# ---------- f: action.yml and callee readers ----------
def uses_action(cid, d):
    return head(cid) + f"""  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/{d}
      - run: echo "DIFF::{cid}end=1"
"""


ACT = """name: {d}
inputs:
{inputs}runs:
  using: composite
  steps:
    - shell: bash
      env:
{env}      run: echo "DIFF::{d}=$VY_A"
"""
C['f01-action-signed-hex'] = uses_action('f01', 'f01')
A['f01'] = ACT.format(d='f01', inputs="  i: {description: i, default: x}\n", env="        VY_A: -0x10\n")
C['f02-action-null-key'] = uses_action('f02', 'f02')
A['f02'] = ACT.format(d='f02', inputs="  i: {description: i, default: x}\n  ~: {description: n}\n", env="        VY_A: a\n")
C['f03-action-cp1252'] = uses_action('f03', 'f03')
A['f03'] = ACT.format(d='f03', inputs="  i: {description: caf\x00, default: x}\n", env="        VY_A: a\n").encode().replace(b'\x00', b'\xe9')
C['f04-action-dup-input'] = uses_action('f04', 'f04')
A['f04'] = ACT.format(d='f04', inputs="  i: {description: i, default: x}\n  i: {description: j, default: y}\n", env="        VY_A: a\n")
C['f05-action-utf16'] = uses_action('f05', 'f05')
A['f05'] = b'\xff\xfe' + ACT.format(d='f05', inputs="  i: {description: i, default: x}\n", env="        VY_A: a\n").encode('utf-16-le')
C['f06-action-directive'] = uses_action('f06', 'f06')
A['f06'] = "%YAML 1.2\n---\n" + ACT.format(d='f06', inputs="  i: {description: i, default: x}\n", env="        VY_A: 0x10\n")
C['f07-action-flow'] = uses_action('f07', 'f07')
A['f07'] = '{name: f07, runs: {using: composite, steps: [{shell: bash, env: {VY_A: 0x10}, run: "echo DIFF::f07=$VY_A"}]}}\n'
C['f08-action-run-typed'] = uses_action('f08', 'f08')
A['f08'] = """name: f08
runs:
  using: composite
  steps:
    - shell: sed s/^/DIFF::f08a=/ {0}
      run: 0x10
    - shell: sed s/^/DIFF::f08b=/ {0}
      run: 1.50
"""
C['f09-action-later-doc'] = uses_action('f09', 'f09')
A['f09'] = ACT.format(d='f09', inputs="  i: {description: i, default: x}\n", env="        VY_A: a\n") + "---\nx: 1\n"
C['f10-action-default-typed'] = head('f10') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/f10
"""
A['f10'] = """name: f10
inputs:
  a: {description: a, default: 0x10}
  b: {description: b, default: 1.50}
  c: {description: c, default: TRUE}
  d: {description: d, default: ~}
  e: {description: e, default: -0.0}
  f: {description: f, default: .inf}
runs:
  using: composite
  steps:
    - shell: python
      env:
        VY_A: ${{ inputs.a }}
        VY_B: ${{ inputs.b }}
        VY_C: ${{ inputs.c }}
        VY_D: ${{ inputs.d }}
        VY_E: ${{ inputs.e }}
        VY_F: ${{ inputs.f }}
""" + APR.split('\n', 1)[1]
C['f11-action-lt-input-key'] = uses_action('f11', 'f11')
A['f11'] = ACT.format(d='f11', inputs="  i: {description: i, default: x}\n  <<: {description: lt}\n", env="        VY_A: a\n")
C['f12-callee-lt-env'] = head('f12') + "  a:\n    uses: ./.github/workflows/_f12.yml\n"
W['_f12.yml'] = "on: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env:\n      VY_A: a\n      <<: b\n    steps:\n" + PR
C['f13-callee-null-key'] = head('f13') + "  a:\n    uses: ./.github/workflows/_f13.yml\n"
W['_f13.yml'] = "on: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env:\n      VY_A: a\n      ~: b\n    steps:\n" + PR
C['f14-callee-signed-hex'] = head('f14') + "  a:\n    uses: ./.github/workflows/_f14.yml\n"
W['_f14.yml'] = "on: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env:\n      VY_A: -0x10\n    steps:\n" + PR
C['f15-callee-cp1252'] = head('f15') + "  a:\n    uses: ./.github/workflows/_f15.yml\n"
W['_f15.yml'] = ("on: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env:\n      VY_A: caf\x00\n    steps:\n" + PR).encode().replace(b'\x00', b'\xe9')
C['f16-callee-typed'] = head('f16') + """  a:
    uses: ./.github/workflows/_f16.yml
    with: {n: 0x10}
  b:
    needs: a
    runs-on: ubuntu-latest
    env:
      VY_O: ${{ needs.a.outputs.o }}
    steps:
""" + PR
W['_f16.yml'] = """on:
  workflow_call:
    inputs:
      n: {type: string}
      d: {type: string, default: 0x11}
    outputs:
      o: {value: 0x12}
jobs:
  c:
    runs-on: ubuntu-latest
    env:
      VY_N: ${{ inputs.n }}
      VY_D: ${{ inputs.d }}
      VY_E: 1.50
    steps:
""" + PR
C['f17-callee-later-doc'] = head('f17') + "  a:\n    uses: ./.github/workflows/_f17.yml\n"
W['_f17.yml'] = "on: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env: {VY_A: a}\n    steps:\n" + PR + "---\nfoo: [bad\n"
C['f18-callee-dup-key'] = head('f18') + "  a:\n    uses: ./.github/workflows/_f18.yml\n"
W['_f18.yml'] = "on: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env:\n      VY_A: a\n      VY_A: b\n    steps:\n" + PR


# ---------- batch 2 ----------
C['u16-nel-in-sq-above'] = (head('u16') + job('a', "    env:\n      VY_X: 'a\u0085b'\n      VY_A: 0x10\n")).encode()
C['u17-ps-in-dq-above'] = (head('u17') + job('a', '    env:\n      VY_X: "a\u2029b"\n      VY_A: 0x10\n')).encode()
C['u18-ls-in-literal-above'] = (head('u18') + job('a', "    env:\n      VY_X: |\n        a\u2028b\n      VY_A: 0x10\n")).encode()
C['u19-ls-in-plain-above'] = (head('u19') + job('a', "    env:\n      VY_X: a\u2028b\n      VY_A: 0x10\n")).encode()
C['u20-ls-same-line-flow'] = (head('u20') + job('a', "    env: {VY_X: 'a\u2028b', VY_A: 0x10}\n")).encode()
C['u21-ls-in-run-above-if'] = (head('u21') + """  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo 'a\u2028b'
      - if: ${{ 'x' }}
        run: echo "DIFF::u21=ran"
      - env: {VY_A: 0x10}
        run: echo "DIFF::u21a=$VY_A"
""").encode()
C['u22-anchor-comment-alias-only'] = head('u22') + job('a', "    env:\n      VY_A: &a # c\n        TRUE\n      VY_B: *a\n      VY_C: &c   # c\n        -.inf\n")
C['t24-needs-trailing-space'] = head('t24') + """  a:
    runs-on: ubuntu-latest
    steps: [{run: echo a}]
  b:
    needs: "a "
    runs-on: ubuntu-latest
    env:
      VY_R: ${{ needs.a.result }}
    steps:
""" + PR
C['t25-id-literal-ref'] = head('t25') + """  a:
    runs-on: ubuntu-latest
    steps:
      - id: |
          sid
        run: echo "o=v" >> "$GITHUB_OUTPUT"
      - env:
          VY_O: ${{ steps.sid.outputs.o }}
          VY_C: ${{ steps.sid.conclusion }}
        shell: python
        run: |
          import os, json
          for k in sorted(os.environ):
            if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""
C['t26-id-spaces'] = head('t26') + """  a:
    runs-on: ubuntu-latest
    steps:
      - id: " sid "
        run: echo "o=v" >> "$GITHUB_OUTPUT"
      - env:
          VY_O: ${{ steps.sid.outputs.o }}
        run: echo "DIFF::t26=$VY_O"
"""
C['t27-needs-list-literal'] = head('t27') + """  a:
    runs-on: ubuntu-latest
    outputs: {o: v}
    steps: [{run: echo a}]
  b:
    needs:
      - |
        a
    runs-on: ubuntu-latest
    env:
      VY_O: ${{ needs.a.outputs.o }}
      VY_R: ${{ needs.a.result }}
    steps:
""" + PR
C['t28-uses-trailing-space'] = head('t28') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: "./.github/actions/show "
        with: {x: a}
"""
C['t29-needs-tab'] = head('t29') + """  a:
    runs-on: ubuntu-latest
    steps: [{run: echo a}]
  b:
    needs: "\\ta"
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::t29=ran"
"""
C['t30-shell-spaces'] = head('t30') + """  a:
    runs-on: ubuntu-latest
    steps:
      - shell: " bash "
        run: echo "DIFF::t30=ran"
"""
C['c01-top-cp1252'] = (head('c01') + job('a', "    env: {VY_A: caf\x00}\n")).encode().replace(b'\x00', b'\xe9')
C['f19-callee-cp1252-ascii-only'] = head('f19') + "  a:\n    uses: ./.github/workflows/_f19.yml\n"
W['_f19.yml'] = ("# caf\x00\non: workflow_call\njobs:\n  c:\n    runs-on: ubuntu-latest\n    env:\n      VY_A: a\n    steps:\n" + PR).encode().replace(b'\x00', b'\xe9')
C['f20-callee-lt-outputs'] = head('f20') + """  a:
    uses: ./.github/workflows/_f20.yml
  b:
    needs: a
    runs-on: ubuntu-latest
    env:
      VY_O: ${{ needs.a.outputs['<<'] }}
    steps:
""" + PR
W['_f20.yml'] = """on:
  workflow_call:
    outputs:
      <<: {value: lt}
jobs:
  c:
    runs-on: ubuntu-latest
    steps: [{run: echo c}]
"""
C['f21-action-ls-sq-above'] = head('f21') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/f21
"""
A['f21'] = ("""name: f21
description: 'a\u2028b'
inputs:
  a: {description: a, default: 0x10}
runs:
  using: composite
  steps:
    - shell: bash
      env:
        VY_A: ${{ inputs.a }}
        VY_B: 0x11
      run: echo "DIFF::f21=$VY_A,$VY_B"
""").encode()
C['f22-action-anchor-comment'] = head('f22') + """  a:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/f22
"""
A['f22'] = """name: f22
runs:
  using: composite
  steps:
    - shell: bash
      env:
        VY_A: # c
          0x10
      run: echo "DIFF::f22=$VY_A"
"""
C['s15-matrix-map-as-defaults'] = head('s15') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        cfg: [&m {VY_A: 0x10}]
    steps:
      - shell: python
        env:
          <<: *m
        run: print('x')
"""
C['s16-matrix-map-as-call-with'] = head('s16') + """  a:
    strategy:
      matrix:
        cfg: [&m {n: 0x10, m: 1.50}]
    uses: ./.github/workflows/_s16.yml
    with: *m
"""
W['_s16.yml'] = """on:
  workflow_call:
    inputs:
      n: {type: string}
      m: {type: string}
jobs:
  c:
    runs-on: ubuntu-latest
    env:
      VY_N: ${{ inputs.n }}
      VY_M: ${{ inputs.m }}
    steps:
""" + PR
C['s17-matrix-anchor-nested-map-env'] = head('s17') + """  a:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        cfg:
          - name: one
            env: &m
              VY_P: 0x10
              VY_Q: 1e3
    env: *m
    steps:
""" + PR


def write(p, body):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(body if isinstance(body, bytes) else body.encode())


def main():
    name = sys.argv[1]
    groups = set(sys.argv[2:]) or set('stumdf')
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    write(os.path.join(d, '.gitattributes'), '* -text\n')
    write(os.path.join(d, 'README.md'), 'VY YAML fuzz cases\n')
    write(os.path.join(d, '.github', 'actions', 'show', 'action.yml'), SHOW)
    n = 0
    for cid, body in C.items():
        if cid[0] not in groups and not any(cid.startswith(g) for g in groups if len(g) > 1):
            continue
        if isinstance(body, str):
            # GitHub needs the repository on disk for a local action (lci does not, ADR 0040)
            body = body.replace("      - uses: ./.github/actions/", "      - uses: actions/checkout@v4\n      - uses: ./.github/actions/")
            body = body.replace("      - uses: |\n", "      - uses: actions/checkout@v4\n      - uses: |\n")
        write(os.path.join(d, '.github', 'workflows', cid + '.yml'), body)
        n += 1
        text = body if isinstance(body, str) else body.decode('latin-1')
        for a, ab in A.items():
            if f'actions/{a}\n' in text:
                write(os.path.join(d, '.github', 'actions', a, 'action.yml'), ab)
        for w, wb in W.items():
            if w in text:
                write(os.path.join(d, '.github', 'workflows', w), wb)
    print(n, 'cases in', d)


if __name__ == '__main__':
    main()
