"""XL: write the minimal fixtures xl-min-* (run them with harness/difftest.py all)."""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JS = 'console.log("DIFF::" + process.env.XL + ".ran=yes");\n'


def fx(name, files):
    only = os.environ.get('XL_ONLY')
    if only and name not in only.split(','):
        return
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    for rel, text in files.items():
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)


HEAD = '''on: push
jobs:
  t:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
'''

# 1. runs.using is case-sensitive for node on GitHub (Linux: node path externals/Node24 missing)
fx('xl-min-usingcase', {
    '.github/actions/upper/action.yml': 'name: upper\ndescription: d\nruns:\n  using: Node24\n  main: index.js\n',
    '.github/actions/upper/index.js': JS,
    '.github/actions/lower/action.yml': 'name: lower\ndescription: d\nruns:\n  using: node24\n  main: index.js\n',
    '.github/actions/lower/index.js': JS,
    '.github/workflows/usingcase.yml': 'name: usingcase\n' + HEAD + '''      - id: upper
        uses: ./.github/actions/upper
        continue-on-error: true
        env: { XL: upper }
      - id: lower
        uses: ./.github/actions/lower
        env: { XL: lower }
      - if: always()
        shell: bash
        run: |
          echo "DIFF::upper.outcome=${{ steps.upper.outcome }}"
          echo "DIFF::lower.outcome=${{ steps.lower.outcome }}"
''',
})

# 2. inputs context keeps the case of the with: key / declared name; lci lowercases
fx('xl-min-inputcase', {
    '.github/actions/c/action.yml': '''name: c
description: d
inputs:
  My-Input: { description: d, default: dflt }
  foo: { description: d }
runs:
  using: composite
  steps:
    - shell: bash
      env: { J: "${{ toJSON(inputs) }}" }
      run: python -c "import os,json;print('DIFF::keys='+json.dumps(sorted(json.loads(os.environ['J']))))"
''',
    '.github/workflows/inputcase.yml': 'name: inputcase\n' + HEAD + '''      - uses: ./.github/actions/c
        with:
          FOO: a
          Zzz: b
''',
})

# 3. deprecationMessage of an input: GitHub warns when the input is given
fx('xl-min-deprmsg', {
    '.github/actions/d/action.yml': '''name: d
description: d
inputs:
  old: { description: d, deprecationMessage: "use new" }
  new: { description: d }
runs:
  using: node24
  main: index.js
''',
    '.github/actions/d/index.js': JS,
    '.github/workflows/deprmsg.yml': 'name: deprmsg\n' + HEAD + '''      - uses: ./.github/actions/d
        env: { XL: d }
        with: { old: x }
''',
})

# 4. an empty with: key: GitHub refuses the workflow file; lci runs it
fx('xl-min-emptykey', {
    '.github/actions/e/action.yml': '''name: e
description: d
inputs:
  a: { description: d }
runs:
  using: node24
  main: index.js
''',
    '.github/actions/e/index.js': JS,
    '.github/workflows/emptykey.yml': 'name: emptykey\n' + HEAD + '''      - uses: ./.github/actions/e
        env: { XL: e }
        with:
          "": x
''',
})
# 5. absolute runs.main (Linux): GitHub runs the absolute path; lci joins it under the action dir
fx('xl-min-absmain', {
    '.github/actions/abs/action.yml': 'name: abs\ndescription: d\nruns:\n  using: node24\n  main: /tmp/xlabs/x.js\n',
    '.github/workflows/absmain.yml': '''name: absmain
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p /tmp/xlabs && echo 'console.log("DIFF::ran=yes")' > /tmp/xlabs/x.js
      - id: abs
        uses: ./.github/actions/abs
        continue-on-error: true
      - if: always()
        run: echo "DIFF::outcome=${{ steps.abs.outcome }}"
''',
})

# 6. composite output declared without value: GitHub has no such key in steps.<id>.outputs
fx('xl-min-outnoval', {
    '.github/actions/o/action.yml': '''name: o
description: d
outputs:
  x: { description: d }
  y: { description: d, value: yv }
runs:
  using: composite
  steps:
    - shell: bash
      run: echo hi
''',
    '.github/workflows/outnoval.yml': 'name: outnoval\n' + HEAD + '''      - id: o
        uses: ./.github/actions/o
      - shell: bash
        env: { J: "${{ toJSON(steps.o.outputs) }}" }
        run: python -c "import os,json;print('DIFF::outputs='+json.dumps(json.loads(os.environ['J']),sort_keys=True))"
''',
})
# 7. empty keys elsewhere (same schema gap as #4?): action.yml inputs "", composite step with: "", step env ""
NODE = 'name: n\ndescription: d\ninputs:\n  a: { description: d }\nruns:\n  using: node24\n  main: index.js\n'
TAIL = '''      - if: always()
        shell: bash
        run: echo "DIFF::outcome=${{ steps.s.outcome }}"
'''
fx('xl-min-emptykey2', {
    '.github/actions/inkey/action.yml': 'name: inkey\ndescription: d\ninputs:\n  "": { description: d }\nruns:\n  using: node24\n  main: index.js\n',
    '.github/actions/inkey/index.js': JS,
    '.github/actions/leaf/action.yml': NODE,
    '.github/actions/leaf/index.js': JS,
    '.github/actions/cwith/action.yml': '''name: cwith
description: d
runs:
  using: composite
  steps:
    - uses: ./.github/actions/leaf
      with:
        "": x
''',
    '.github/workflows/inkey.yml': 'name: inkey\n' + HEAD + '''      - id: s
        uses: ./.github/actions/inkey
        continue-on-error: true
        env: { XL: inkey }
''' + TAIL,
    '.github/workflows/cwith.yml': 'name: cwith\n' + HEAD + '''      - id: s
        uses: ./.github/actions/cwith
        continue-on-error: true
        env: { XL: cwith }
''' + TAIL,
    '.github/workflows/envkey.yml': 'name: envkey\n' + HEAD + '''      - id: s
        shell: bash
        env: { "": x }
        run: echo "DIFF::envkey.ran=yes"
''' + TAIL,
})
# 8. composite continue-on-error / failing step / failure() + always() (fuzz2 c_coe, c_fail did not load)
#    + with: an object from the event payload (fuzz1 with_objexpr, xl_tool repo had no remote)
SH = '''    - shell: bash
      if: {cond}
      run: echo "DIFF::{key}=${{{{ steps.bad.outcome }}}}/${{{{ steps.bad.conclusion }}}}/${{{{ job.status }}}}"
'''
fx('xl-min-ccoe', {
    '.github/actions/coe/action.yml': '''name: coe
description: d
outputs:
  o: { description: d, value: "${{ steps.bad.outcome }}/${{ steps.bad.conclusion }}" }
runs:
  using: composite
  steps:
    - id: bad
      shell: bash
      continue-on-error: true
      run: exit 3
''' + SH.format(cond='success()', key='coe.after') + SH.format(cond='failure()', key='coe.fail'),
    '.github/actions/cfail/action.yml': '''name: cfail
description: d
runs:
  using: composite
  steps:
    - id: bad
      shell: bash
      run: exit 4
    - shell: bash
      run: echo "DIFF::cfail.next=ran"
''' + SH.format(cond='failure()', key='cfail.fail') + SH.format(cond='always()', key='cfail.always')
    + SH.format(cond='success()', key='cfail.succ'),
    '.github/actions/leaf/action.yml': NODE,
    '.github/actions/leaf/index.js': JS,
    '.github/workflows/ccoe.yml': 'name: ccoe\n' + HEAD + '''      - id: coe
        uses: ./.github/actions/coe
      - id: cfail
        uses: ./.github/actions/cfail
        continue-on-error: true
      - id: cfail2
        if: always()
        uses: ./.github/actions/cfail
      - id: obj
        if: always()
        uses: ./.github/actions/leaf
        continue-on-error: true
        env: { XL: obj }
        with:
          a: ${{ github.event.repository.owner }}
      - if: always()
        shell: bash
        run: |
          echo "DIFF::coe.o=${{ steps.coe.outcome }}/${{ steps.coe.conclusion }}/${{ steps.coe.outputs.o }}"
          echo "DIFF::cfail.o=${{ steps.cfail.outcome }}/${{ steps.cfail.conclusion }}"
          echo "DIFF::cfail2.o=${{ steps.cfail2.outcome }}/${{ steps.cfail2.conclusion }}"
          echo "DIFF::obj.o=${{ steps.obj.outcome }}/${{ steps.obj.conclusion }}"
  ok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ok=yes"
''',
})
print('ok')
