"""VK: YAML parsing fuzz (action.yml forms, key case, line ends, multi-line expressions, structure).

  python findings/vk_gen.py <fixture>     writes fixtures/<fixture>/ (one case per workflow file)

Each workflow prints DIFF::<case>.<part>.<VKname>=<json> for every VK* process variable (python step), so no
toJSON(env). Local action cases get their own .github/actions/<case>/action.yml.
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PRINTER = r'''import json, os, re
s = lambda k: re.sub(r'[^A-Za-z0-9_.-]', lambda m: '_x%X_' % ord(m.group()), k)
for k in sorted(os.environ):
    if k[:2].upper() == 'VK':
        print('DIFF::CASE.PART.' + s(k) + '=' + json.dumps(os.environ[k]))
print('DIFF::CASE.PART.ran=1')
'''


def ind(text, n):
    return ''.join((' ' * n + l) if l.strip() else l for l in text.splitlines(True))


def printer(case, part='w', n=6, env=''):
    """A python step at list indent n. env: lines already indented at n+4."""
    t = ' ' * n + '- shell: python\n'
    if env:
        t += ' ' * n + '  env:\n' + env
    t += ' ' * n + '  run: |\n' + ind(PRINTER.replace('CASE', case).replace('PART', part), n + 4)
    return t


def wf(case, env=None, pre='', head='', job_extra='', tail='', steps=None):
    t = head + f'name: {case}\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n' + job_extra
    t += '    steps:\n' + pre + (steps if steps is not None else printer(case))
    if env is not None:
        t += '    env:\n' + env
    return t + tail


def act_wf(case, with_=None, post=''):
    t = f'name: {case}\non: push\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n'
    t += '      - uses: actions/checkout@v4\n'
    t += f'      - uses: ./.github/actions/{case}\n'
    if with_:
        t += '        with:\n' + with_
    return t + post + printer(case)


def act(case, inputs, step_env='', extra_steps='', head='', top=''):
    """inputs: lines at indent 2 (under inputs:). Every input name is echoed as VKI_<NAME>."""
    names = []
    for l in inputs.splitlines():
        if l.startswith('  ') and not l.startswith('   ') and l.strip().endswith(':'):
            names.append(l.strip()[:-1])
    env = ''.join(f"          VKI_{n.upper()}: ${{{{ inputs.{n} }}}}\n" for n in names) + step_env
    t = head + f'name: {case}\ndescription: d\n' + top
    if inputs:
        t += 'inputs:\n' + inputs
    t += 'runs:\n  using: composite\n  steps:\n' + extra_steps + printer(case, 'a', 4, env)
    return t


C = {}   # workflow file name -> str|bytes
A = {}   # action dir name -> str|bytes


def add(name, text, action=None):
    C[name] = text
    if action is not None:
        A[name.split('-')[0]] = action


def to_bytes(t):
    return t if isinstance(t, bytes) else t.encode('utf-8')


def eol(t, mode):
    if mode == 'crlf':
        return t.replace('\n', '\r\n')
    if mode == 'cr':
        return t.replace('\n', '\r')
    if mode == 'mixed':
        ls = t.split('\n')
        return ''.join(l + ('\r\n', '\r', '\n')[i % 3] for i, l in enumerate(ls[:-1])) + ls[-1]
    return t


TYPED = ('      VK_HEX: 0x10\n      VK_FLT: 1.50\n      VK_BOO: True\n      VK_EXP: 1e3\n      VK_OCT: 0o17\n'
         '      VK_NUL: ~\n      VK_TXT: plain\n      VK_QUO: "0x10"\n')


def cases_action():
    # a01 typed defaults
    inputs = ('  hex:\n    default: 0x10\n  flt:\n    default: 1.50\n  boo:\n    default: True\n  nul:\n    default: ~\n'
              '  emp:\n    default:\n  exp:\n    default: 1e3\n  yes:\n    default: yes\n  dec:\n    default: 017\n'
              '  inf:\n    default: .inf\n  und:\n    default: 1_000\n  dat:\n    default: 2024-01-01\n'
              '  sex:\n    default: 00:30\n  big:\n    default: 12345678901234567890\n  neg:\n    default: -.5\n'
              '  oct:\n    default: 0o17\n  nan:\n    default: -.nan\n  plus:\n    default: +1\n  one:\n    default: 1.0\n')
    add('a01-act-default-typed', act_wf('a01'), act('a01', inputs))
    # a02 block scalar defaults
    inputs = ('  lit:\n    default: |\n      l1\n      l2\n  strip:\n    default: |-\n      s1\n\n\n  keep:\n    default: |+\n      k1\n\n\n'
              '  fold:\n    default: >\n      f1\n      f2\n\n      f3\n  foldstrip:\n    default: >-\n      g1\n      g2\n'
              '  foldkeep:\n    default: >+\n      h1\n\n  ind:\n    default: |2\n        i1\n      i2\n'
              '  dq:\n    default: "q1\n      q2"\n  tab:\n    default: |\n      t\tab\n')
    add('a02-act-default-block', act_wf('a02'), act('a02', inputs))
    # a03 required forms (each own file)
    for i, v in enumerate(['yes', '1', "'true'", 'TRUE', '~', 'on']):
        c = f'a03{"abcdef"[i]}'
        add(f'{c}-act-required-{["yes", "one", "qtrue", "TRUE", "null", "on"][i]}', act_wf(c, '          r: given\n'),
            act(c, f'  r:\n    required: {v}\n    default: d\n'))
    # a04 typed values in composite steps (env, with to a nested action, name)
    step_env = TYPED.replace('      VK', '          VK')
    add('a04-act-steps-typed', act_wf('a04'), act('a04', '  x:\n    default: x\n', step_env=step_env))
    # a05 CRLF, a06 CR only, a07 BOM+CRLF, a08 no final newline, a09 mixed
    base = act('CASE', '  hex:\n    default: 0x10\n  boo:\n    default: True\n  lit:\n    default: |\n      l1\n      l2\n'
                       '  flt:\n    default: 1.50\n', step_env='          VK_E: 1e3\n          VK_K: |+\n            k\n\n')
    add('a05-act-crlf', act_wf('a05'), eol(base.replace('CASE', 'a05'), 'crlf').encode())
    add('a06-act-cr', act_wf('a06'), eol(base.replace('CASE', 'a06'), 'cr').encode())
    add('a07-act-bom-crlf', act_wf('a07'), b'\xef\xbb\xbf' + eol(base.replace('CASE', 'a07'), 'crlf').encode())
    add('a08-act-nofinalnl', act_wf('a08'), base.replace('CASE', 'a08').rstrip('\n').encode())
    add('a09-act-mixed-eol', act_wf('a09'), eol(base.replace('CASE', 'a09'), 'mixed').encode())
    # a10 two documents, a11 doc markers, a12 tab indentation
    add('a10-act-two-docs', act_wf('a10'), act('a10', '  x:\n    default: 0x10\n') + '---\nname: second\n')
    add('a11-act-doc-markers', act_wf('a11'), '--- # start\n' + act('a11', '  x:\n    default: 0x10\n') + '...\n# after\n')
    add('a12-act-tab-indent', act_wf('a12'), act('a12', '  x:\n\tdefault: 0x10\n'))
    # a13 dup key case
    add('a13-act-dup-input-case', act_wf('a13'), act('a13', '  x:\n    default: a\n  X:\n    default: b\n'))
    # a14 anchors / aliases
    add('a14-act-anchor-alias', act_wf('a14'),
        act('a14', '  x:\n    default: &d 0x10\n  y:\n    default: *d\n  z:\n    default: &b True\n',
            step_env='          VK_X: *d\n          VK_Z: *b\n          VK_W: &w 1.50\n          VK_V: *w\n'))
    # a15 alias of a whole env mapping between composite steps
    a15 = act('a15', '  x:\n    default: v\n', extra_steps=('    - shell: python\n      env: &e\n        VK_M: 0x10\n        VK_N: one\n'
                                                           '      run: print("first")\n'))
    a15 = a15.replace("          VKI_X: ${{ inputs.x }}\n", "          VKI_X: ${{ inputs.x }}\n").replace(
        '    - shell: python\n      env:\n          VKI_X', '    - shell: python\n      env:\n          VKI_X')
    # second step uses the alias as env
    a15 = a15.replace('      env:\n          VKI_X: ${{ inputs.x }}\n', '      env: *e\n')
    add('a15-act-alias-env-map', act_wf('a15'), a15)
    # a16 merge key in composite env
    add('a16-act-merge-key', act_wf('a16'),
        act('a16', '', extra_steps='    - shell: python\n      env: &e\n        VK_M: m\n      run: print("first")\n',
            step_env='          <<: *e\n          VK_O: own\n'))
    # a17-a22 key case
    good = act('CASE', '  x:\n    default: dx\n')
    add('a17-act-keycase-Runs', act_wf('a17'), good.replace('CASE', 'a17').replace('runs:\n', 'Runs:\n'))
    add('a18-act-keycase-Using', act_wf('a18'), good.replace('CASE', 'a18').replace('  using: composite', '  Using: composite'))
    add('a19-act-keycase-Inputs', act_wf('a19'), good.replace('CASE', 'a19').replace('inputs:\n', 'Inputs:\n'))
    add('a20-act-keycase-Default', act_wf('a20'), good.replace('CASE', 'a20').replace('    default: dx', '    Default: dx'))
    add('a21-act-keycase-Steps', act_wf('a21'), good.replace('CASE', 'a21').replace('  steps:\n', '  Steps:\n'))
    add('a22-act-keycase-Run', act_wf('a22'), good.replace('CASE', 'a22').replace('      run: |', '      Run: |'))
    add('a23-act-keycase-Shell', act_wf('a23'), good.replace('CASE', 'a23').replace('    - shell: python', '    - Shell: python'))
    add('a24-act-keycase-Env', act_wf('a24'), good.replace('CASE', 'a24').replace('      env:\n', '      Env:\n'))
    add('a25-act-keycase-NAME', act_wf('a25'), good.replace('CASE', 'a25').replace('name: a25\n', 'NAME: a25\n'))
    # a26 flow-style action.yml with typed defaults
    pr = PRINTER.replace('CASE', 'a26').replace('PART', 'a').replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    flow = ('{name: a26, description: d, inputs: {hex: {default: 0x10}, boo: {default: True}, flt: {default: 1.50}},'
            ' runs: {using: composite, steps: [{shell: python, env: {VKI_HEX: "${{ inputs.hex }}", VKI_BOO: "${{ inputs.boo }}",'
            ' VKI_FLT: "${{ inputs.flt }}", VK_E: 1e3, VK_T: TRUE}, run: "' + pr + '"}]}}\n')
    add('a26-act-flow', act_wf('a26'), flow)
    # a27 unknown top-level key that holds anchors
    a27 = act('a27', '  x:\n    default: *dx\n', head='x-defs:\n  dx: &dx 0x10\n  ev: &ev hello\n', step_env='          VK_EV: *ev\n')
    add('a27-act-xdefs-anchors', act_wf('a27'), a27)
    # a28 outputs typed values
    a28 = act('a28', '', top='outputs:\n  hex:\n    value: 0x10\n  boo:\n    value: True\n  lit:\n    value: |\n      o1\n  nul:\n    value: ~\n')
    post = ('      - shell: python\n        env:\n          VK_HEX: ${{ steps.a.outputs.hex }}\n          VK_BOO: ${{ steps.a.outputs.boo }}\n'
            '          VK_LIT: ${{ steps.a.outputs.lit }}\n          VK_NUL: ${{ steps.a.outputs.nul }}\n'
            '        run: |\n' + ind(PRINTER.replace('CASE', 'a28').replace('PART', 'o'), 10))
    w = act_wf('a28').replace('      - uses: ./.github/actions/a28\n', '      - uses: ./.github/actions/a28\n        id: a\n') + post
    add('a28-act-outputs-typed', w, a28)
    # a29 composite step if: typed
    a29 = act('a29', '', extra_steps=('    - if: 0x0\n      shell: python\n      run: print("DIFF::a29.if0x0=ran")\n'
                                      '    - if: TRUE\n      shell: python\n      run: print("DIFF::a29.ifTRUE=ran")\n'
                                      '    - if: 1.0\n      shell: python\n      run: print("DIFF::a29.if1.0=ran")\n'))
    add('a29-act-if-typed', act_wf('a29'), a29)
    # a30 with: block values into the action (literal/folded/keep, typed)
    a30w = ('          lit: |\n            w1\n            w2\n          keep: |+\n            k\n\n          fold: >-\n            f1\n            f2\n'
            '          hex: 0x10\n          one: 1.0\n          ind: |1\n             sp\n            x\n')
    add('a30-act-with-blocks', act_wf('a30', a30w),
        act('a30', '  lit:\n    default: ""\n  keep:\n    default: ""\n  fold:\n    default: ""\n  hex:\n    default: ""\n'
                   '  one:\n    default: ""\n  ind:\n    default: ""\n'))


def cases_keycase():
    p = printer
    base = wf('CASE', env='      VK_A: a\n')
    reps = {
        'k01-job-Env': ('    env:\n', '    Env:\n'),
        'k02-job-RUNS-ON': ('    runs-on: ubuntu-latest\n', '    RUNS-ON: ubuntu-latest\n'),
        'k03-step-Run': ('        run: |\n', '        Run: |\n'),
        'k04-step-Shell': ('      - shell: python\n', '      - Shell: python\n'),
        'k05-top-On': ('on: push\n', 'On: push\n'),
        'k06-top-Jobs': ('jobs:\n', 'Jobs:\n'),
        'k07-top-Name': ('name: CASE\n', 'Name: CASE\n'),
        'k08-job-Steps': ('    steps:\n', '    Steps:\n'),
        'k09-top-true-key': ('on: push\n', 'true: push\n'),
        'k10-top-on-yes': ('on: push\n', 'on: yes\n'),
        'k11-top-on-complex-key': ('on: push\n', '? on\n: push\n'),
        'k12-top-on-quoted': ('on: push\n', '"on": push\n'),
        'k13-top-ON': ('on: push\n', 'ON: push\n'),
        'k14-job-Runs-On': ('    runs-on: ubuntu-latest\n', '    Runs-On: ubuntu-latest\n'),
    }
    for name, (a, b) in reps.items():
        c = name.split('-')[0]
        assert a in base, name
        add(name, base.replace(a, b, 1).replace('CASE', c))
    # step-level keys on a step with id/if/with/continue-on-error/timeout
    st = ('      - id: s1\n        if: true\n        continue-on-error: false\n        timeout-minutes: 5\n'
          '        name: n\n        env:\n          VK_S: s\n        shell: python\n        run: |\n'
          + ind(PRINTER.replace('CASE', 'CASE').replace('PART', 's'), 10))
    sbase = wf('CASE', steps=st)
    sreps = {'k15-step-If': '        if: true\n', 'k16-step-ID': '      - id: s1\n', 'k17-step-Env': '        env:\n',
             'k18-step-Name': '        name: n\n', 'k19-step-Continue-On-Error': '        continue-on-error: false\n',
             'k20-step-Timeout-Minutes': '        timeout-minutes: 5\n'}
    newk = {'k15': 'If', 'k16': 'ID', 'k17': 'Env', 'k18': 'Name', 'k19': 'Continue-On-Error', 'k20': 'Timeout-Minutes'}
    oldk = {'k15': 'if', 'k16': 'id', 'k17': 'env', 'k18': 'name', 'k19': 'continue-on-error', 'k20': 'timeout-minutes'}
    for name, a in sreps.items():
        c = name.split('-')[0]
        t = sbase.replace('CASE', c)
        assert a in t, name
        add(name, t.replace(a, a.replace(oldk[c] + ':', newk[c] + ':', 1), 1))
    # with / uses on a step
    w = act_wf('k21', '          x: given\n')
    add('k21-step-With', w.replace('        with:\n', '        With:\n'), act('k21', '  x:\n    default: dx\n'))
    add('k22-step-Uses', act_wf('k22').replace('      - uses: ./', '      - Uses: ./'), act('k22', '  x:\n    default: dx\n'))
    # job-level keys
    jb = wf('CASE', job_extra='    needs: []\n    if: true\n    timeout-minutes: 5\n    continue-on-error: false\n'
                              '    defaults:\n      run:\n        shell: bash\n    strategy:\n      matrix:\n        v: [1]\n')
    jreps = {'k23-job-If': ('    if: true\n', '    If: true\n'), 'k24-job-Needs': ('    needs: []\n', '    Needs: []\n'),
             'k25-job-Strategy': ('    strategy:\n', '    Strategy:\n'), 'k26-job-Matrix': ('      matrix:\n', '      Matrix:\n'),
             'k27-job-Defaults': ('    defaults:\n', '    Defaults:\n'), 'k28-job-defaults-Run': ('      run:\n        shell', '      Run:\n        shell'),
             'k29-job-Timeout-Minutes': ('    timeout-minutes: 5\n', '    Timeout-Minutes: 5\n')}
    for name, (a, b) in jreps.items():
        c = name.split('-')[0]
        assert a in jb, name
        add(name, jb.replace(a, b, 1).replace('CASE', c))
    add('k30-control', jb.replace('CASE', 'k30'))
    add('k31-env-dup-case', wf('k31', env='      VK_A: a\n      vk_a: b\n'))


def cases_eol():
    t = wf('CASE', env=TYPED + '      VK_LIT: |\n        l1\n        l2\n      VK_AN: &an 0x11\n      VK_AL: *an\n')
    add('r01-cr-typed', eol(t.replace('CASE', 'r01'), 'cr').encode())
    add('r02-mixed-typed', eol(t.replace('CASE', 'r02'), 'mixed').encode())
    add('r03-crlf-typed', eol(t.replace('CASE', 'r03'), 'crlf').encode())
    add('r04-bom-cr-typed', b'\xef\xbb\xbf' + eol(t.replace('CASE', 'r04'), 'cr').encode())
    # CR only: step if/name/with typed
    w = act_wf('r05', '          x: 0x10\n          y: True\n')
    add('r05-cr-with-typed', eol(w, 'cr').encode(), act('r05', '  x:\n    default: d\n  y:\n    default: d\n'))
    # CR only with a run script in bash: print the script bytes
    bash = ('      - shell: bash\n        run: |\n          echo one\n          python3 -c \'import json,sys;print("DIFF::r06.script="+json.dumps(open(sys.argv[1],"rb").read().decode()))\' "$0"\n')
    add('r06-cr-run-bash', eol(wf('r06', pre=bash), 'cr').encode())


def cases_expr():
    env = ('      VK_1: |-\n        ${{ format(\'{0}-{1}\',\n          \'a\',\n          \'b\') }}\n'
           '      VK_2: >-\n        ${{ format(\'{0}\',\n        \'f\') }}\n'
           '      VK_3: "${{ format(\'{0}\',\n        \'q\') }}"\n'
           '      VK_4: ${{ \'a\' }}\n        ${{ \'c\' }}\n'
           '      VK_5: |\n        ${{ \'x\' }}\n\n'
           '      VK_6: >\n        ${{ format(\'{0}\',\n            \'more\') }}\n'
           '      VK_7: ${{ \'a\' }} # trailing comment\n')
    add('x01-expr-multiline-pack', wf('x01', env=env))
    add('x02-expr-literal-newline', wf('x02', env="      VK_S: |-\n        ${{ 'a\n        b' }}\n"))
    add('x03-expr-run-split', wf('x03', pre="      - run: |\n          echo \"DIFF::x03.r=${{\n            'multi' }}\"\n"))
    add('x04-expr-plain-hash', wf('x04', env="      VK_H: ${{ 'a #b' }}\n"))
    add('x05-expr-with-block', act_wf('x05', "          v: |-\n            ${{ format(\n              '{0}', 'w') }}\n"),
        act('x05', '  v:\n    default: d\n'))
    add('x06-expr-crlf-split', eol(wf('x06', env="      VK_C: |-\n        ${{ format('{0}',\n          'c') }}\n"), 'crlf').encode())
    add('x07-expr-dq-escaped-newline', wf('x07', env='      VK_D: "${{ format(\'{0}\',\\n \'d\') }}"\n'))
    add('x08-expr-in-key-like', wf('x08', env="      VK_K: \"${{ 'k' }}: v\"\n      VK_L: ${{ 'k' }}: v\n"))
    add('x09-expr-literal-tab', wf('x09', env="      VK_T: \"${{ format('{0}',\t'tab') }}\"\n"))


def cases_typed():
    for c, v in [('y01', '.inf'), ('y02', '.nan'), ('y03', '-.inf'), ('y04', '0x0'), ('y05', '0.0'), ('y06', '1e0'),
                 ('y07', 'yes'), ('y08', 'on'), ('y09', 'Off'), ('y10', '0o0'), ('y11', '-0'), ('y12', '1_0')]:
        st = (f'      - if: {v}\n        run: echo "DIFF::{c}.if=ran"\n      - if: always()\n        run: echo "DIFF::{c}.after=ran"\n')
        add(f'{c}-step-if-{v.replace(".", "dot")}', wf(c, steps=st))
    # matrix numbers through expressions (one leg)
    m = ('    strategy:\n      matrix:\n        v: [[1.0, 1e3, 0x1F, 017, .inf, "00:30", 2024-01-01, 1_000, 12345678901234567890, 0.1e-6, 1E+2, -.0, 0o17, 1:30, 0.5]]\n')
    env = ''
    for i in range(15):
        env += f"      VK_F{i:02d}: ${{{{ format('{{0}}', matrix.v[{i}]) }}}}\n"
        env += f"      VK_S{i:02d}: ${{{{ matrix.v[{i}] }}}}\n"
    env += ("      VK_C1: ${{ matrix.v[0] == '1' }}\n      VK_C2: ${{ matrix.v[0] == '1.0' }}\n      VK_C3: ${{ matrix.v[2] == '0x1F' }}\n"
            "      VK_C4: ${{ matrix.v[3] == 17 }}\n      VK_C5: ${{ matrix.v[13] == '1:30' }}\n      VK_C6: ${{ matrix.v[6] == '2024-01-01' }}\n"
            "      VK_C7: ${{ matrix.v[8] == 12345678901234567890 }}\n      VK_J: ${{ toJSON(matrix.v) }}\n")
    t = wf('y20', env=env, job_extra="    name: ${{ 't' }}\n" + m)
    add('y20-matrix-numbers-expr', t)
    # typed names (step names listed in GitHub job steps)
    st = ('      - name: 0x10\n        run: echo a\n      - name: 1.50\n        run: echo b\n      - name: True\n        run: echo c\n'
          '      - name: |\n          lit\n        run: echo d\n      - name: ~\n        run: echo e\n') + printer('y21')
    add('y21-step-names-typed', wf('y21', steps=st))
    # job output, concurrency group, working-directory typed
    add('y22-job-outputs-typed',
        'name: y22\non: push\njobs:\n  s:\n    runs-on: ubuntu-latest\n    outputs:\n      hex: 0x10\n      boo: True\n      flt: 1.50\n'
        '      lit: |\n        o1\n    steps:\n      - run: echo s\n  t:\n    needs: s\n    runs-on: ubuntu-latest\n    env:\n'
        '      VK_HEX: ${{ needs.s.outputs.hex }}\n      VK_BOO: ${{ needs.s.outputs.boo }}\n      VK_FLT: ${{ needs.s.outputs.flt }}\n'
        '      VK_LIT: ${{ needs.s.outputs.lit }}\n    steps:\n' + printer('y22'))


def cases_struct():
    pr = PRINTER.replace('CASE', 'w01').replace('PART', 'w').replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
    add('w01-flow-job', 'name: w01\non: push\njobs: {t: {runs-on: ubuntu-latest, env: {VK_A: 0x10, VK_B: True, VK_C: 1.50, VK_D: "x"},'
        ' steps: [{shell: python, run: "' + pr + '"}]}}\n')
    import json
    pr2 = PRINTER.replace('CASE', 'w02').replace('PART', 'w')
    doc = {"name": "w02", "on": "push", "jobs": {"t": {"runs-on": "ubuntu-latest", "env": {"VK_A": "0x10", "VK_N": 16},
                                                        "steps": [{"shell": "python", "run": pr2}]}}}
    add('w02-json-workflow', json.dumps(doc, indent=2) + '\n')
    env = ('      VK_A: # c1\n        v1\n      VK_B: v2 #c2\n      VK_C: v3#c3\n      VK_D: |  # c4\n        v4\n'
           '      # c5 between\n      VK_E:     v5    # c6\n      VK_F: {}\n')
    add('w03-comments-pack', wf('w03', env=env.replace('      VK_F: {}\n', '')))
    jobs = ''
    for j in ['_a', 'a-', 'a__b', 'A1-_', '_', 'a-1']:
        jobs += f'  {j}:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::w04.{j.replace("-", "M")}=ran"\n'
    add('w04-jobids-ok', 'name: w04\non: push\njobs:\n' + jobs)
    for c, j in [('w05', 'j\u00f6b'), ('w06', '1a'), ('w07', '-a'), ('w08', 'job\U0001F600'), ('w09', 'a.b')]:
        add(f'{c}-jobid-bad', f'name: {c}\non: push\njobs:\n  {j}:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::{c}.ran=1"\n')
    add('w10-env-names-odd', wf('w10', env='      VK_\u00e9: e\n      VK_\U0001F600: emoji\n      VK_-: dash\n      VK_.: dot\n      "VK_ sp": space\n      VK_=: eq\n'))
    add('w11-tab-indent', wf('w11', env='      VK_A: a\n').replace('      VK_A: a\n', '\tVK_A: a\n'))
    add('w12-key-order', 'jobs:\n  t:\n    steps:\n' + printer('w12') + '    runs-on: ubuntu-latest\non: push\nname: w12\n')
    add('w13-stepid-bad', wf('w13', pre='      - id: 1a\n        run: echo x\n'))
    add('w14-stepid-ok', wf('w14', pre='      - id: _\n        run: echo "DIFF::w14.u=ran"\n      - id: a-\n        run: echo "DIFF::w14.d=ran"\n'))


def cases_round2():
    # b: anchors in action.yml (GitHub: "Anchors are not currently supported")
    add('b01-act-anchor-only', act_wf('b01'), act('b01', '  x:\n    default: &d dx\n'))
    add('b02-act-alias-step-env', act_wf('b02'), act('b02', '  x:\n    default: dx\n',
                                                     step_env='          VK_X: &x anch\n          VK_Y: *x\n'))
    add('b03-act-anchor-steps-seq', act_wf('b03'), act('b03', '  x:\n    default: dx\n').replace('  steps:\n', '  steps: &s\n'))
    add('b04-act-anchor-runs', act_wf('b04'), act('b04', '  x:\n    default: dx\n').replace('runs:\n', 'runs: &r\n'))
    add('b05-act-anchor-description', act_wf('b05'), act('b05', '  x:\n    default: dx\n').replace('description: d\n', 'description: &dd d\n'))
    # c: input/output property names and required: forms
    for c, k in [('c01', 'Default'), ('c02', 'DEFAULT'), ('c03', 'dEfAuLt')]:
        add(f'{c}-act-input-{k}', act_wf(c), act(c, f'  x:\n    {k}: dx\n'))
    for c, v in [('c04', 'maybe'), ('c05', '[a]'), ('c06', '{a: b}'), ('c07', "''"), ('c08', '2'), ('c09', '${{ true }}'),
                 ('c10', 'True'), ('c11', 'off')]:
        add(f'{c}-act-required-{c}', act_wf(c), act(c, f'  x:\n    required: {v}\n    default: dx\n'))
    C['c12-act-input-Required-case'] = act_wf('c12')
    A['c12'] = act('c12', '  x:\n    Required: true\n    default: dx\n')
    a = act('c13', '', top='outputs:\n  o:\n    Value: ov\n  p:\n    VALUE: pv\n  q:\n    value: qv\n')
    post = ('      - shell: python\n        env:\n          VK_O: ${{ steps.a.outputs.o }}\n          VK_P: ${{ steps.a.outputs.p }}\n'
            '          VK_Q: ${{ steps.a.outputs.q }}\n        run: |\n' + ind(PRINTER.replace('CASE', 'c13').replace('PART', 'o'), 10))
    add('c13-act-output-Value-case', act_wf('c13').replace('      - uses: ./.github/actions/c13\n', '      - uses: ./.github/actions/c13\n        id: a\n') + post, a)
    add('c14-act-input-null-def', act_wf('c14'), act('c14', '  x:\n').replace('  x:\n', '  x: ~\n'))
    A['c14'] = A['c14'].replace('VKI_X', 'VKI_X')
    add('c15-act-input-scalar-def', act_wf('c15'), act('c15', '  x:\n').replace('inputs:\n  x:\n', 'inputs:\n  x: hello\n'))
    add('c16-act-inputs-null', act_wf('c16'), act('c16', '').replace('description: d\n', 'description: d\ninputs: ~\n'))
    add('c17-act-input-deprecation-case', act_wf('c17', '          x: given\n'), act('c17', '  x:\n    DeprecationMessage: old\n    default: dx\n'))
    # d: typed with: inside a composite to a nested action
    d01 = act('d01', '', extra_steps='    - uses: ./.github/actions/d01in\n      with:\n        hex: 0x10\n        boo: True\n        flt: 1.50\n        lit: |+\n          k\n\n')
    add('d01-act-nested-with-typed', act_wf('d01'), d01)
    A['d01in'] = act('d01in', '  hex:\n    default: ""\n  boo:\n    default: ""\n  flt:\n    default: ""\n  lit:\n    default: ""\n')
    # y: if forms (-.inf, -Infinity and friends), matrix numbers without .inf
    for c, v in [('y30', '-.inf'), ('y31', '-.Inf'), ('y32', '${{ -Infinity }}'), ('y33', '-Infinity'), ('y34', '+.inf')]:
        st = (f'      - if: {v}\n        run: echo "DIFF::{c}.if=ran"\n      - if: always()\n        run: echo "DIFF::{c}.after=ran"\n')
        add(f'{c}-step-if', wf(c, steps=st))
    m = '    strategy:\n      matrix:\n        v: [[1.0, 1e3, 0x1F, 017, "00:30", 2024-01-01, 1_000, 12345678901234567890, 0.1e-6, 1E+2, 0o17, 1:30, 0.5]]\n'
    env = ''
    for i in range(13):
        env += f"      VK_F{i:02d}: ${{{{ format('{{0}}', matrix.v[{i}]) }}}}\n"
    env += ("      VK_C1: ${{ matrix.v[0] == '1' }}\n      VK_C2: ${{ matrix.v[0] == '1.0' }}\n      VK_C3: ${{ matrix.v[2] == '0x1F' }}\n"
            "      VK_C4: ${{ matrix.v[3] == 17 }}\n      VK_C5: ${{ matrix.v[11] == '1:30' }}\n      VK_C6: ${{ matrix.v[5] == '2024-01-01' }}\n"
            "      VK_C7: ${{ matrix.v[7] == 12345678901234567890 }}\n      VK_C8: ${{ matrix.v[6] == 1000 }}\n      VK_J: ${{ toJSON(matrix.v) }}\n")
    add('y40-matrix-numbers-expr', wf('y40', env=env, job_extra="    name: t\n" + m))


def main():
    fx = sys.argv[1]
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.exists(d):
        shutil.rmtree(d)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    if fx == 'vk-fuzz2':
        cases_round2()
    else:
        cases_action(); cases_keycase(); cases_eol(); cases_expr(); cases_typed(); cases_struct()
    for n, t in C.items():
        open(os.path.join(wd, n + '.yml'), 'wb').write(to_bytes(t))
    for n, t in A.items():
        ad = os.path.join(d, '.github', 'actions', n)
        os.makedirs(ad, exist_ok=True)
        open(os.path.join(ad, 'action.yml'), 'wb').write(to_bytes(t))
    open(os.path.join(d, '.gitattributes'), 'w', newline='\n').write('* -text\n')
    open(os.path.join(d, 'difftest.json'), 'w', newline='\n').write('{"lci_args": ["--parallel", "1"]}\n')
    open(os.path.join(d, 'README.md'), 'w', newline='\n').write('VK YAML parsing fuzz; generated by findings/vk_gen.py\n')
    print(len(C), 'workflows', len(A), 'actions')


if __name__ == '__main__':
    main()
