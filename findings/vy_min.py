"""VY: write the minimal fixtures fixtures/vy-min-* (matrix os: ubuntu-latest, windows-latest).

  python findings/vy_min.py
"""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PR = """      - shell: python
        run: |
          import os, json
          for k in sorted(os.environ):
            if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""
SHOW = """name: show
inputs:
  x: {description: x}
  y: {description: y}
runs:
  using: composite
  steps:
    - shell: python
      env:
        VY_IX: ${{ inputs.x }}
        VY_IY: ${{ inputs.y }}
      run: |
        import os, json
        for k in sorted(os.environ):
          if k.startswith('VY_'): print('DIFF::%s.%s=%s' % (os.environ['GITHUB_JOB'], k, json.dumps(os.environ[k])))
"""
OS = "    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n"

F = {}
# F1: a mapping anchored in strategy.matrix, used through an alias as env:/with:/outputs:
F['vy-min-matrixmap'] = {'.github/workflows/ci.yml': """name: matrixmap
on: push
jobs:
  a:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
        cfg: [&m {VY_P: 0x10, VY_Q: 1.50, VY_R: True, VY_S: 1e3}]
        w: [&w {x: 0x11, y: TRUE}]
    env: *m
    outputs: *m
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/show
        with: *w
""" + PR + """  b:
    needs: a
""" + OS + """    env:
      VY_OUT_P: ${{ needs.a.outputs.VY_P }}
      VY_OUT_Q: ${{ needs.a.outputs.VY_Q }}
    steps:
""" + PR, '.github/actions/show/action.yml': SHOW}

# F2: an anchor followed by a comment, the value on the next line
F['vy-min-anchorcomment'] = {'.github/workflows/ci.yml': """name: anchorcomment
on: push
jobs:
  a:
""" + OS + """    env:
      VY_A: &a # the value is on the next line
        0x10
      VY_B: *a
      VY_C: &c   # comment
        1.50
      VY_D: &d
        TRUE
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/show
        with:
          x: &x # comment
            0x11
          y: *x
""" + PR, '.github/actions/show/action.yml': SHOW}

# F3: a raw LS / NEL / PS inside a quoted scalar before a typed plain scalar
F['vy-min-unibreak'] = {'.github/workflows/ci.yml': ("""name: unibreak
on: push
jobs:
  a:
""" + OS + """    env:
      VY_X: 'a b'
      VY_A: 0x10
    steps:
      - env:
          VY_Y: "c d"
          VY_B: 1.50
""" + "        " + PR[8:] + """  b:
""" + OS + """    env: {VY_Z: 'e\u0085f', VY_C: TRUE}
    steps:
""" + PR).encode('utf-8')}

# F4: whitespace around step id, needs and uses
F['vy-min-trim'] = {'.github/workflows/ci.yml': """name: trim
on: push
jobs:
  a:
""" + OS + """    steps: [{run: echo a}]
  b:
    needs: "a "
""" + OS + """    steps:
      - uses: actions/checkout@v4
      - id: " sid "
        shell: bash
        run: echo "o=v" >> "$GITHUB_OUTPUT"
      - id: |
          lit
        shell: bash
        run: echo "o=w" >> "$GITHUB_OUTPUT"
      - uses: "./.github/actions/show "
        with:
          x: ${{ steps.sid.outputs.o }}
          y: ${{ steps.lit.outputs.o }}
""", '.github/actions/show/action.yml': SHOW}

# F5: a later YAML document with a syntax error
F['vy-min-laterdoc'] = {'.github/workflows/ci.yml': """name: laterdoc
on: push
jobs:
  a:
""" + OS + """    env: {VY_A: first}
    steps:
""" + PR + """---
foo: [unclosed
"""}

# F6a: << as a plain key in step with:, job outputs and a reusable call with:
F['vy-min-ltwf'] = {'.github/workflows/ci.yml': """name: ltwf
on: push
jobs:
  a:
""" + OS + """    outputs:
      <<: lt-out
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/show
        with:
          x: one
          <<: two
  b:
    needs: a
    uses: ./.github/workflows/_called.yml
    with:
      <<: ${{ needs.a.outputs['<<'] }}
""", '.github/workflows/_called.yml': """on:
  workflow_call:
    inputs:
      "<<": {type: string}
jobs:
  c:
""" + OS + """    env:
      VY_LT: ${{ inputs['<<'] }}
    steps:
""" + PR, '.github/actions/show/action.yml': SHOW}

# F6b: << as a plain key in a composite action.yml (input name, step env)
F['vy-min-ltaction'] = {'.github/workflows/ci.yml': """name: ltaction
on: push
jobs:
  a:
""" + OS + """    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/lt
        with: {x: one}
      - shell: bash
        run: echo "DIFF::after=1"
""", '.github/actions/lt/action.yml': """name: lt
inputs:
  x: {description: x}
  <<: {description: lt, default: d}
runs:
  using: composite
  steps:
    - shell: bash
      env:
        VY_X: ${{ inputs.x }}
        <<: e
      run: echo "DIFF::lt=$VY_X,${{ inputs['<<'] }}"
"""}

# F7: action.yml in Windows-1252 (not UTF-8)
F['vy-min-actcp1252'] = {'.github/workflows/ci.yml': """name: actcp1252
on: push
jobs:
  a:
""" + OS + """    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/cp
      - shell: bash
        run: echo "DIFF::after=1"
""", '.github/actions/cp/action.yml': """name: cp
description: caf\x00 au lait
runs:
  using: composite
  steps:
    - shell: bash
      env: {VY_A: "caf\x00"}
      run: echo "DIFF::cp=$VY_A"
""".encode('utf-8').replace(b'\x00', b'\xe9')}


# F8 (main only): a called workflow with a Windows-1252 byte (in a comment only)
F['vy-min-calleecp1252'] = {'.github/workflows/ci.yml': """name: calleecp1252
on: push
jobs:
  a:
    uses: ./.github/workflows/_called.yml
""", '.github/workflows/_called.yml': ("""# caf\x00
on: workflow_call
jobs:
  c:
""" + OS + """    env: {VY_A: a}
    steps:
""" + PR).encode('utf-8').replace(b'\x00', b'\xe9')}

# F9 (main only): action.yml composite env -0x10 and input default -0.0
F['vy-min-actsigned'] = {'.github/workflows/ci.yml': """name: actsigned
on: push
jobs:
  a:
""" + OS + """    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/sg
      - shell: bash
        run: echo "DIFF::after=1"
""", '.github/actions/sg/action.yml': """name: sg
inputs:
  e: {description: e, default: -0.0}
runs:
  using: composite
  steps:
    - shell: bash
      env:
        VY_A: -0x10
        VY_E: ${{ inputs.e }}
      run: echo "DIFF::sg=$VY_A,$VY_E"
"""}


def main():
    for name, files in F.items():
        d = os.path.join(ROOT, 'fixtures', name)
        if os.path.exists(d):
            shutil.rmtree(d)
        files = dict(files)
        files['.gitattributes'] = '* -text\n'
        files['difftest.json'] = '{"lci_args": ["--parallel", "1"]}\n'
        for rel, body in files.items():
            p = os.path.join(d, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, 'wb') as f:
                f.write(body if isinstance(body, bytes) else body.encode('utf-8'))
        print(name)


if __name__ == '__main__':
    main()
