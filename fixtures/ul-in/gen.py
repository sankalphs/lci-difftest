"""Generates the actions and workflows of ul-in. Run from this folder: python gen.py"""
import json, os

A = '.github/actions'


def w(path, text):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', newline='\n', encoding='utf-8') as f:
        f.write(text)


RAN = "console.log('DIFF::' + process.env.UL_CASE + '.ran=' + (process.env.INPUT_X || 'yes'));\n"

# echo: prints INPUT_A and INPUT_D as JSON (unset when missing).
w(f'{A}/echo/action.yml', 'name: echo\ndescription: d\ninputs:\n  a: { description: a }\n'
  "  d: { description: d, default: DEF }\nruns:\n  using: node24\n  main: echo.js\n")
w(f'{A}/echo/echo.js', "for (const n of ['A', 'D']) {\n  const v = process.env['INPUT_' + n];\n"
  "  console.log('DIFF::' + process.env.UL_CASE + '.' + n + '=' + (v === undefined ? 'unset' : JSON.stringify(v)));\n}\n")

# odd: input names with = tab newline and blanks; prints every INPUT_ name (hex) and value.
w(f'{A}/odd/action.yml', 'name: odd\ndescription: d\ninputs:\n'
  '  "a=b": { description: d, default: "eq" }\n'
  '  "t\\tb": { description: d, default: "tab" }\n'
  '  "n\\nb": { description: d, default: "nl" }\n'
  '  " lead": { description: d, default: "lead" }\n'
  '  "trail ": { description: d, default: "trail" }\n'
  'runs:\n  using: node24\n  main: odd.js\n')
w(f'{A}/odd/odd.js', "const ks = Object.keys(process.env).filter((k) => k.toUpperCase().startsWith('INPUT_')).sort();\n"
  "for (const k of ks) console.log('DIFF::' + process.env.UL_CASE + '.' + Buffer.from(k).toString('hex') + '=' + JSON.stringify(process.env[k]));\n"
  "console.log('DIFF::' + process.env.UL_CASE + '.count=' + ks.length);\n")

# lazy_*: an input default GitHub cannot load; the step gives the input.
LAZY = {
    'lazy_ok': '${{ github.event_name }}',
    'lazy_env': '${{ env.UL_X }}',
    'lazy_steps': '${{ steps.s.outputs.o }}',
    'lazy_unk': '${{ nosuch.x }}',
    'lazy_syn': "${{ 'a }}",
    'lazy_fn': '${{ success() }}',
    'lazy_inputs': '${{ inputs.y }}',
}
for name, dflt in LAZY.items():
    w(f'{A}/{name}/action.yml', f'name: {name}\ndescription: d\ninputs:\n  x:\n    description: d\n'
      f'    default: "{dflt}"\nruns:\n  using: node24\n  main: index.js\n')
    w(f'{A}/{name}/index.js', RAN)
w(f'{A}/lazy_cenv/action.yml', 'name: lazy_cenv\ndescription: d\ninputs:\n  x:\n    description: d\n'
  '    default: "${{ env.UL_X }}"\nruns:\n  using: composite\n  steps:\n'
  '    - shell: bash\n      run: echo "DIFF::${UL_CASE}.ran=${{ inputs.x }}"\n')

# outv: node action output with value:.
w(f'{A}/outv/action.yml', 'name: outv\ndescription: d\noutputs:\n  o:\n    description: d\n    value: fixed\n'
  '  p:\n    description: d\n    value: ${{ github.event_name }}\nruns:\n  using: node24\n  main: index.js\n')
w(f'{A}/outv/index.js', RAN)

# runs.env / runs.args / runs.steps / runs.image on a node action.
w(f'{A}/runsenv/action.yml', 'name: runsenv\ndescription: d\nruns:\n  using: node24\n  main: index.js\n'
  '  env:\n    UL_RE: fromruns\n')
w(f'{A}/runsenv/index.js', "console.log('DIFF::' + process.env.UL_CASE + '.re=' + (process.env.UL_RE || 'unset'));\n")
w(f'{A}/runsextra/action.yml', 'name: runsextra\ndescription: d\nruns:\n  using: node24\n  main: index.js\n'
  '  args: [a, b]\n  image: alpine\n  steps:\n    - run: echo "DIFF::extra.step=ran"\n      shell: bash\n')
w(f'{A}/runsextra/index.js', RAN)

# entry file forms.
ENTRY = {
    'e_trail': 'index.js/',
    'e_dotdot': 'nosuch/../index.js',
    'e_dslash': './/index.js',
    'e_dots': './././index.js',
    'e_uni': '\u00f1\u00fc.js',
    'e_pct': 'a%41.js',
    'e_hash': 'a#b.js',
    'e_sym': 'lnk/../index.js',
}
for name, main in ENTRY.items():
    w(f'{A}/{name}/action.yml', f'name: {name}\ndescription: d\nruns:\n  using: node24\n  main: "{main}"\n')
    w(f'{A}/{name}/index.js', RAN)
for name, fn in [('e_uni', '\u00f1\u00fc.js'), ('e_pct', 'a%41.js'), ('e_hash', 'a#b.js')]:
    w(f'{A}/{name}/{fn}', RAN)
# e_sym: lnk -> sub/deep (symlink from difftest.json); sub/index.js marks the physical path.
w(f'{A}/e_sym/sub/deep/.keep', '')
w(f'{A}/e_sym/sub/index.js', "console.log('DIFF::' + process.env.UL_CASE + '.ran=physical');\n")
w(f'{A}/e_emptymain/action.yml', 'name: e_emptymain\ndescription: d\nruns:\n  using: node24\n  main: ""\n')
w(f'{A}/e_nomain/action.yml', 'name: e_nomain\ndescription: d\nruns:\n  using: node24\n')
w(f'{A}/e_spacepost/action.yml', 'name: e_spacepost\ndescription: d\nruns:\n  using: node24\n  main: index.js\n  post: " "\n')
w(f'{A}/e_spacepost/index.js', RAN)
w(f'{A}/e_emptypost/action.yml', 'name: e_emptypost\ndescription: d\nruns:\n  using: node24\n  main: index.js\n  post: ""\n')
w(f'{A}/e_emptypost/index.js', RAN)

MATRIX = "    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }\n    runs-on: ${{ matrix.os }}\n"


def wf(fname, jobs):
    w(f'.github/workflows/{fname}', f'name: {fname[:-4]}\non: push\njobs:\n' + jobs)


def steps(cases, extra_if=None):
    """cases: list of (id, uses, with-dict or None)."""
    s = '    steps:\n      - uses: actions/checkout@v4\n'
    rep = []
    for cid, uses, with_ in cases:
        s += f'      - id: {cid}\n        continue-on-error: true\n'
        if extra_if and cid in extra_if:
            s += f'        if: {extra_if[cid]}\n'
        s += f'        uses: {uses}\n        env: {{ UL_CASE: {cid} }}\n'
        if with_ is not None:
            s += '        with:\n' + ''.join(f'          {k}: {v}\n' for k, v in with_.items())
        rep.append(f'          echo "DIFF::{cid}.outcome=${{{{ steps.{cid}.outcome }}}}"')
    s += '      - if: always()\n        shell: bash\n        run: |\n' + '\n'.join(rep) + '\n'
    return s


E = './.github/actions/echo'
ins = [
    ('n_null', E, {'d': '${{ null }}'}),
    ('n_nullout', E, {'d': '${{ steps.nope.outputs.x }}'}),
    ('n_emptyexpr', E, {'d': "${{ '' }}"}),
    ('n_empty', E, {'d': "''"}),
    ('n_true', E, {'a': '${{ true }}'}),
    ('n_num10', E, {'a': '${{ 1.0 }}'}),
    ('n_hex', E, {'a': '${{ 0x10 }}'}),
    ('n_cmp', E, {'a': '${{ 1 == 1 }}'}),
    ('n_fj', E, {'a': "${{ fromJSON('1.50') }}"}),
    ('n_neg', E, {'a': '${{ -1.5 }}'}),
    ('n_concat', E, {'a': 'x${{ null }}y${{ true }}z'}),
    ('n_lit_yes', E, {'a': 'yes', 'd': 'NO'}),
    ('n_lit_oct', E, {'a': '0o17', 'd': '+1'}),
    ('n_odd', './.github/actions/odd', None),
    ('n_odd_with', './.github/actions/odd', {'"a=b"': 'W1', '"t\\tb"': 'W2', '" lead"': 'W3'}),
]
wf('inputs.yml', '  inputs:\n' + MATRIX + steps(ins))

lazy = [(n, f'./.github/actions/{n}', {'x': 'given'}) for n in list(LAZY) + ['lazy_cenv']]
wf('lazy.yml', '  lazy:\n' + MATRIX + '    env: { UL_X: fromenv }\n' + steps(lazy))

meta = [
    ('m_outv', './.github/actions/outv', None),
    ('m_runsenv', './.github/actions/runsenv', None),
    ('m_runsextra', './.github/actions/runsextra', None),
]
metajob = '  meta:\n' + MATRIX + steps(meta)
metajob += ('      - if: always()\n        shell: bash\n        env:\n          O: ${{ steps.m_outv.outputs.o }}\n'
            '          P: ${{ steps.m_outv.outputs.p }}\n          J: ${{ toJSON(steps.m_outv.outputs) }}\n'
            '        run: |\n          echo "DIFF::outv.o=[$O]" && echo "DIFF::outv.p=[$P]"\n'
            '          echo "DIFF::outv.json=$(echo "$J" | tr -d \' \\n\')"\n')
wf('meta.yml', metajob)

entry = [(n, f'./.github/actions/{n}', None) for n in list(ENTRY) + ['e_emptymain', 'e_nomain', 'e_spacepost', 'e_emptypost']]
wf('entry.yml', '  entry:\n' + MATRIX + steps(entry, extra_if={'e_sym': "runner.os == 'Linux'"}))
