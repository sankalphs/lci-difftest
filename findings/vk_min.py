"""VK: write the minimal fixtures (python findings/vk_min.py)."""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEAD = ('name: {n}\non: push\njobs:\n  t:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
        '    runs-on: ${{{{ matrix.os }}}}\n    defaults:\n      run:\n        shell: bash\n')


def fx(name, files):
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    files = dict(files)
    files['.gitattributes'] = '* -text\n'
    files['difftest.json'] = '{"lci_args": ["--parallel", "1"]}\n'
    for p, t in files.items():
        fp = os.path.join(d, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, 'wb').write(t if isinstance(t, bytes) else t.encode())


# 1. CR-only line ends: typed scalars keep their source text (workflow env and action.yml)
wf = HEAD.format(n='creol') + ('    env:\n      VK_HEX: 0x10\n      VK_BOO: True\n      VK_FLT: 1.50\n    steps:\n'
                               '      - uses: actions/checkout@v4\n      - uses: ./.github/actions/cr\n'
                               '      - run: echo "DIFF::wfenv=$VK_HEX,$VK_BOO,$VK_FLT"\n')
act = ('name: cr\ndescription: d\ninputs:\n  x:\n    default: 0x10\n  y:\n    default: True\nruns:\n  using: composite\n'
       '  steps:\n    - shell: bash\n      env:\n        VK_E: 1e3\n      run: echo "DIFF::act=${{ inputs.x }},${{ inputs.y }},$VK_E"\n')
fx('vk-min-creol', {'.github/workflows/creol.yml': wf.replace('\n', '\r'),
                    '.github/workflows/lf.yml': wf.replace('name: creol', 'name: lf').replace('DIFF::wfenv', 'DIFF::lfenv')
                    .replace('./.github/actions/cr', './.github/actions/lf'),
                    '.github/actions/cr/action.yml': act.replace('\n', '\r'),
                    '.github/actions/lf/action.yml': act.replace('DIFF::act', 'DIFF::lfact')})

# 2. action.yml required: values that are not YAML booleans
def ract(v):
    return (f'name: r\ndescription: d\ninputs:\n  x:\n    required: {v}\n    default: dx\nruns:\n  using: composite\n'
            '  steps:\n    - shell: bash\n      run: echo "DIFF::{k}=${{ inputs.x }}"\n')
wf = HEAD.format(n='required') + ('    steps:\n      - uses: actions/checkout@v4\n'
                                  '      - uses: ./.github/actions/one\n        with:\n          x: given\n'
                                  '      - uses: ./.github/actions/qtrue\n'
                                  '      - uses: ./.github/actions/maybe\n'
                                  '      - run: echo "DIFF::after=ran"\n')
fx('vk-min-required', {'.github/workflows/required.yml': wf,
                       '.github/actions/one/action.yml': ract('1').replace('{k}', 'one'),
                       '.github/actions/qtrue/action.yml': ract("'true'").replace('{k}', 'qtrue'),
                       '.github/actions/maybe/action.yml': ract('maybe').replace('{k}', 'maybe')})

# 3. input property names are case-insensitive on GitHub (Default:, DEFAULT:)
def dact(k):
    return (f'name: d\ndescription: d\ninputs:\n  x:\n    {k}: dx\nruns:\n  using: composite\n'
            '  steps:\n    - shell: bash\n      run: echo "DIFF::' + k + '=${{ inputs.x }}"\n')
wf = HEAD.format(n='defaultcase') + ('    steps:\n      - uses: actions/checkout@v4\n      - uses: ./.github/actions/a\n'
                                     '      - uses: ./.github/actions/b\n      - uses: ./.github/actions/c\n')
fx('vk-min-defaultcase', {'.github/workflows/defaultcase.yml': wf, '.github/actions/a/action.yml': dact('Default'),
                          '.github/actions/b/action.yml': dact('DEFAULT'), '.github/actions/c/action.yml': dact('default')})

# 4. if: -.inf (GitHub -Infinity, truthy) refused by lci
wf = HEAD.format(n='neginf') + ('    steps:\n      - if: -.inf\n        run: echo "DIFF::neginf=ran"\n'
                                '      - run: echo "DIFF::after=ran"\n')
fx('vk-min-neginf', {'.github/workflows/neginf.yml': wf})
print('ok')

# 5. an anchor anywhere in a local action.yml: GitHub refuses the action ("Anchors are not currently supported")
def aact(top, x):
    return (f'name: a\ndescription: {top}\ninputs:\n  x:\n    default: {x}\nruns:\n  using: composite\n'
            '  steps:\n    - shell: bash\n      run: echo "DIFF::' + ('anch' if '&' in top + x else 'plain') + '=${{ inputs.x }}"\n')
wf = HEAD.format(n='actanchor') + ('    steps:\n      - uses: actions/checkout@v4\n      - uses: ./.github/actions/plain\n'
                                   '      - uses: ./.github/actions/anch\n      - run: echo "DIFF::after=ran"\n')
fx('vk-min-actanchor', {'.github/workflows/actanchor.yml': wf, '.github/actions/plain/action.yml': aact('d', 'dx'),
                        '.github/actions/anch/action.yml': aact('d', '&d dx')})

# 6. the expression -Infinity (GitHub: a number) is refused by lci
wf = HEAD.format(n='neginfexpr') + ('    steps:\n      - if: ${{ -Infinity }}\n        run: echo "DIFF::ifexpr=ran"\n'
                                    '      - run: echo "DIFF::val=${{ -Infinity }},${{ -Infinity < 0 }},${{ format(\'{0}\', -Infinity) }}"\n')
fx('vk-min-neginfexpr', {'.github/workflows/neginfexpr.yml': wf})
print('ok2')

# 7. big / long numbers in the matrix compared in expressions
wf = ('name: bignum\non: push\njobs:\n  t:\n    name: t ${{ matrix.os }}\n    strategy:\n      matrix:\n'
      '        os: [ubuntu-latest, windows-latest]\n        v: [[12345678901234567890, 123456789.12345678, 0.1, 9007199254740993, 1e300]]\n'
      '    runs-on: ${{ matrix.os }}\n    defaults:\n      run:\n        shell: bash\n    steps:\n      - env:\n'
      "          C1: ${{ matrix.v[0] == 12345678901234567890 }}\n"
      "          C2: ${{ matrix.v[0] == 1.23456789012346E+19 }}\n"
      "          C3: ${{ matrix.v[1] == 123456789.12345678 }}\n"
      "          C4: ${{ matrix.v[1] == 123456789.123457 }}\n"
      "          C5: ${{ matrix.v[2] == 0.1 }}\n"
      "          C6: ${{ matrix.v[3] == 9007199254740992 }}\n"
      "          C7: ${{ matrix.v[3] == 9007199254740993 }}\n"
      "          C8: ${{ matrix.v[4] == 1e300 }}\n"
      "          C9: ${{ fromJSON('[123456789.12345678]')[0] == 123456789.12345678 }}\n"
      "          F1: ${{ format('{0}', matrix.v[1]) }}\n"
      "          J: ${{ toJSON(matrix.v) }}\n"
      '        run: for k in C1 C2 C3 C4 C5 C6 C7 C8 C9 F1; do echo "DIFF::$k=${!k}"; done; echo "DIFF::J=$(echo $J)"\n')
fx('vk-min-bignum', {'.github/workflows/bignum.yml': wf})
print('ok3')
