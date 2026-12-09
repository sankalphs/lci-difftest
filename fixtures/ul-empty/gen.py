"""Generates ul-empty: one local action per empty ("") or null (~) action.yml value.
Run from this folder: python gen.py"""
import os

A = '.github/actions'


def w(path, text):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', newline='\n', encoding='utf-8') as f:
        f.write(text)


RAN = "console.log('DIFF::' + process.env.UL_CASE + '.ran=yes');\n"


def node(name='n', desc='d', extra_top='', runs_extra='', inputs='', outputs=''):
    return (f'name: {name}\ndescription: {desc}\n{extra_top}{inputs}{outputs}'
            f'runs:\n  using: node24\n  main: index.js\n{runs_extra}')


def comp(step_extra='', outputs='', run='echo "DIFF::${UL_CASE}.ran=yes"'):
    return (f'name: c\ndescription: d\n{outputs}runs:\n  using: composite\n  steps:\n'
            f'    - shell: bash\n      run: {run}\n{step_extra}')


CASES = {}
for v, tag in (('""', 'e'), ('~', 'z')):
    CASES[f'{tag}_name'] = ('n', node(name=v))
    CASES[f'{tag}_desc'] = ('n', node(desc=v))
    CASES[f'{tag}_author'] = ('n', node(extra_top=f'author: {v}\n'))
    CASES[f'{tag}_pre'] = ('n', node(runs_extra=f'  pre: {v}\n'))
    CASES[f'{tag}_preif'] = ('n', node(runs_extra=f'  pre-if: {v}\n'))
    CASES[f'{tag}_postif'] = ('n', node(runs_extra=f'  post: index.js\n  post-if: {v}\n'))
    CASES[f'{tag}_post'] = ('n', node(runs_extra=f'  post: {v}\n'))
    CASES[f'{tag}_indesc'] = ('n', node(inputs=f'inputs:\n  x:\n    description: {v}\n'))
    CASES[f'{tag}_indef'] = ('n', node(inputs=f'inputs:\n  x:\n    description: d\n    default: {v}\n'))
    CASES[f'{tag}_inreq'] = ('n', node(inputs=f'inputs:\n  x:\n    description: d\n    required: {v}\n'))
    CASES[f'{tag}_indepr'] = ('n', node(inputs=f'inputs:\n  x:\n    description: d\n    deprecationMessage: {v}\n'))
    CASES[f'{tag}_input'] = ('n', node(inputs=f'inputs:\n  x: {v}\n'))
    CASES[f'{tag}_inputs'] = ('n', node(inputs=f'inputs: {v}\n'))
    CASES[f'{tag}_outdesc'] = ('n', node(outputs=f'outputs:\n  o:\n    description: {v}\n'))
    CASES[f'{tag}_output'] = ('n', node(outputs=f'outputs:\n  o: {v}\n'))
    CASES[f'{tag}_outputs'] = ('n', node(outputs=f'outputs: {v}\n'))
    CASES[f'{tag}_icon'] = ('n', node(extra_top=f'branding:\n  icon: {v}\n  color: blue\n'))
    CASES[f'{tag}_branding'] = ('n', node(extra_top=f'branding: {v}\n'))
    CASES[f'{tag}_coutval'] = ('c', comp(outputs=f'outputs:\n  o:\n    description: d\n    value: {v}\n'))
    CASES[f'{tag}_cname'] = ('c', comp(step_extra=f'      name: {v}\n'))
    CASES[f'{tag}_cid'] = ('c', comp(step_extra=f'      id: {v}\n'))
    CASES[f'{tag}_cif'] = ('c', comp(step_extra=f'      if: {v}\n'))
    CASES[f'{tag}_cwd'] = ('c', comp(step_extra=f'      working-directory: {v}\n'))
    CASES[f'{tag}_ccoe'] = ('c', comp(step_extra=f'      continue-on-error: {v}\n'))
    CASES[f'{tag}_cenv'] = ('c', comp(step_extra=f'      env: {v}\n'))
    CASES[f'{tag}_cenvval'] = ('c', comp(step_extra=f'      env:\n        K: {v}\n'))
    CASES[f'{tag}_crun'] = ('c', comp(run=v) + '    - shell: bash\n      run: echo "DIFF::${UL_CASE}.ran2=yes"\n')
    CASES[f'{tag}_cshell'] = ('c', 'name: c\ndescription: d\nruns:\n  using: composite\n  steps:\n'
                              f'    - shell: {v}\n      run: echo "DIFF::${{UL_CASE}}.ran=yes"\n')
    CASES[f'{tag}_csteps'] = ('c', f'name: c\ndescription: d\nruns:\n  using: composite\n  steps: {v}\n')
    CASES[f'{tag}_cuses'] = ('c', 'name: c\ndescription: d\nruns:\n  using: composite\n  steps:\n'
                             f'    - uses: {v}\n    - shell: bash\n      run: echo "DIFF::${{UL_CASE}}.ran=yes"\n')

for case, (kind, yml) in CASES.items():
    w(f'{A}/{case}/action.yml', yml)
    if kind == 'n':
        w(f'{A}/{case}/index.js', RAN)

MATRIX = "    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }\n    runs-on: ${{ matrix.os }}\n"
for tag in ('e', 'z'):
    ids = [c for c in CASES if c.startswith(tag + '_')]
    s = f'name: {tag}\non: push\njobs:\n  {tag}:\n' + MATRIX + '    steps:\n      - uses: actions/checkout@v4\n'
    for c in ids:
        s += f'      - id: {c}\n        continue-on-error: true\n        uses: ./.github/actions/{c}\n        env: {{ UL_CASE: {c} }}\n'
    s += '      - if: always()\n        shell: bash\n        run: |\n'
    s += ''.join(f'          echo "DIFF::{c}.outcome=${{{{ steps.{c}.outcome }}}}"\n' for c in ids)
    w(f'.github/workflows/{tag}.yml', s)
