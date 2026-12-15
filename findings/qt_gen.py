"""QT: generate size/count-limit fixtures. Usage: python findings/qt_gen.py <fixture>"""
import json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def job(key, extra='', steps=None, runs_on='ubuntu-latest'):
    steps = steps or [f'      - run: echo "DIFF::{key}=ran"\n']
    return (f'name: {key}\non: push\njobs:\n  t:\n    runs-on: {runs_on}\n    timeout-minutes: 2\n{extra}'
            '    steps:\n' + ''.join(steps))


def pad_to(text, size, ch='x'):
    """Append comment lines so that the UTF-8 file has exactly size bytes."""
    b = len(text.encode())
    cb = len(ch.encode())
    out = [text]
    while True:
        room = size - b
        if room <= 0:
            break
        if room <= 3 + cb * 100:
            # last line: '#' + fill + '\n'
            n = room - 2
            k, r = divmod(n, cb)
            line = '#' + ch * k + 'y' * r + '\n'
        else:
            line = '#' + ch * 100 + '\n'
        out.append(line)
        b += len(line.encode())
    s = ''.join(out)
    assert len(s.encode()) == size, (len(s.encode()), size)
    return s


def expr_len_case(key, payload_char, total_units, unit='utf16'):
    """startsWith('PAYLOAD', 'x') whose length (UTF-16 units) is total_units."""
    over = len("startsWith('") + len("', 'x')")
    per = 2 if ord(payload_char) > 0xFFFF else 1
    n = (total_units - over) // per
    e = "startsWith('" + payload_char * n + "', 'x')"
    return e


def utf16(s):
    return sum(2 if ord(c) > 0xFFFF else 1 for c in s)


def gen_load1(d):
    w = os.path.join(d, '.github', 'workflows')
    files = {}
    files['ctrl.yml'] = job('ctrl')
    # A. file size (bytes), ASCII padding
    for size in (500000, 512000, 512001, 516000, 520000, 524288, 524289, 528000):
        files[f'fs{size}.yml'] = pad_to(job(f'fs{size}'), size)
    # non-ASCII padding: bytes over 512000, chars under it
    files['fsu600k.yml'] = pad_to(job('fsu600k'), 600000, 'é')   # ~300k chars
    files['fsc700k.yml'] = pad_to(job('fsc700k'), 700002, '中')  # ~233k chars
    # B. YAML depth: matrix value of nested sequences; lci counts root mapping=1 ... matrix=5
    for D in (49, 50, 51, 52, 55):
        k = D - 5
        v = '[' * k + '1' + ']' * k
        extra = f'    strategy:\n      matrix:\n        v: {v}\n'
        files[f'yd{D}.yml'] = job(f'yd{D}', extra)
    for D in (50, 51):
        # v: [ {a: {a: ... 1}} ]  sequence (6) then D-6 mappings
        m = D - 6
        v = '[' + '{a: ' * m + '1' + '}' * m + ']'
        extra = f'    strategy:\n      matrix:\n        v: {v}\n'
        files[f'ydm{D}.yml'] = job(f'ydm{D}', extra)
    # C. expression length
    def run_expr(key, e, pre='', post=''):
        return [f'      - run: |\n          echo "DIFF::{key}=${{{{{pre}{e}{post}}}}}"\n']
    for L in (21000, 21001):
        e = expr_len_case('', 'x', L)
        assert utf16(e) == L
        files[f'el{L}.yml'] = job(f'el{L}', steps=run_expr(f'el{L}', e, ' ', ' '))
    e = expr_len_case('', 'é', 15019)  # 15019 chars, ~30000 bytes
    files['elu15k.yml'] = job('elu15k', steps=run_expr('elu15k', e, ' ', ' '))
    e = expr_len_case('', 'é', 20999)  # 20999 chars, ~42000 bytes
    files['elu20999.yml'] = job('elu20999', steps=run_expr('elu20999', e, ' ', ' '))
    e = expr_len_case('', '\U0001F600', 14019)  # 7000 emoji: 14019 UTF-16, 28019 bytes
    files['ele14k.yml'] = job('ele14k', steps=run_expr('ele14k', e, ' ', ' '))
    e = expr_len_case('', '\U0001F600', 21001)  # UTF-16 21001, runes ~10510
    files['ele21001.yml'] = job('ele21001', steps=run_expr('ele21001', e, ' ', ' '))
    e = expr_len_case('', 'x', 20990)
    files['elw.yml'] = job('elw', steps=run_expr('elw', e, ' ' * 300, ' ' * 300))
    # bare if:
    for key, ch, L in (('ifa21001', 'x', 21001), ('ifa21000', 'x', 21000), ('ifu15k', 'é', 15019)):
        e = '!' + expr_len_case('', ch, L - 1).replace("'x')", "'Q')")  # true: the step runs
        assert utf16(e) == L, (utf16(e), L)
        steps = [f'      - if: "{e}"\n        run: echo "DIFF::{key}=ran"\n']
        files[f'{key}.yml'] = job(key, steps=steps)
    # D. expression depth
    def nest_paren(n):
        return '(' * n + 'true' + ')' * n
    for n in (49, 50):
        files[f'dp{n}.yml'] = job(f'dp{n}', steps=run_expr(f'dp{n}', nest_paren(n), ' ', ' '))
    def nest_index(n):
        s = "github['sha']"
        for _ in range(n - 1):
            s = 'github[' + s + ']'
        return s + ' == null'
    for n in (49, 50, 51, 60):
        files[f'di{n}.yml'] = job(f'di{n}', steps=run_expr(f'di{n}', nest_index(n), ' ', ' '))
    for n in (51, 60):
        files[f'dn{n}.yml'] = job(f'dn{n}', steps=run_expr(f'dn{n}', '!' * n + 'false', ' ', ' '))
    # 30 parens around 30 nested indexes
    files['dm60.yml'] = job('dm60', steps=run_expr('dm60', '(' * 30 + nest_index(30) + ')' * 30, ' ', ' '))
    # E. local composite with a non-ASCII expression of 15019 chars (bytes ~30000)
    e = expr_len_case('', 'é', 15019)
    act = os.path.join(d, '.github', 'actions', 'qtu')
    os.makedirs(act, exist_ok=True)
    open(os.path.join(act, 'action.yml'), 'w', encoding='utf-8', newline='\n').write(
        "name: qtu\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: |\n"
        f'        echo "DIFF::acu15k=${{{{ {e} }}}}"\n')
    files['acu15k.yml'] = job('acu15k', steps=['      - uses: actions/checkout@v4\n', '      - uses: ./.github/actions/qtu\n'])
    os.makedirs(w, exist_ok=True)
    for f, t in files.items():
        open(os.path.join(w, f), 'w', encoding='utf-8', newline='\n').write(t)
        assert os.path.getsize(os.path.join(w, f)) < 1 << 20
    print(len(files), 'files')


def gen_load2(d):
    w = os.path.join(d, '.github', 'workflows')
    files = {'ctrl.yml': job('ctrl')}
    def sx(n, q='x'):  # startsWith('xxx', 'q') of exactly n chars
        e = "startsWith('" + 'x' * (n - 19) + "', '" + q + "')"
        assert len(e) == n
        return e
    # A. long run: text with one short expression
    for n in (20000, 22000, 30000):
        steps = [f'      - run: |\n          # {"y" * n}\n          echo "DIFF::rt{n}=${{{{ github.event_name }}}}"\n']
        files[f'rt{n}.yml'] = job(f'rt{n}', steps=steps)
    # run: text of 22000 chars, no expression (control)
    files['rtn22000.yml'] = job('rtn22000', steps=[f'      - run: |\n          # {"y" * 22000}\n          echo "DIFF::rtn22000=ran"\n'])
    # two expressions of 11000 chars in one value
    e = sx(11000)
    files['two11k.yml'] = job('two11k', steps=[f'      - run: |\n          echo "DIFF::two11k=${{{{ {e} }}}}${{{{ {e} }}}}"\n'])
    # whole value = one expression (no format wrapper)
    for n in (20999, 21000):
        e = sx(n)
        steps = [f'      - env:\n          X: ${{{{ {e} }}}}\n        run: echo "DIFF::whole{n}=$X"\n']
        files[f'whole{n}.yml'] = job(f'whole{n}', steps=steps)
    # env value with text around one expression of 20990 chars
    e = sx(20990)
    files['envtxt.yml'] = job('envtxt', steps=[f'      - env:\n          X: "a ${{{{ {e} }}}}"\n        run: echo "DIFF::envtxt=$X"\n'])
    # bare if: sizes around the success() && (...) wrapper; and with a status function
    for n in (20980, 20985, 20986, 20990):
        e = '!' + sx(n - 1, 'Q')
        files[f'ifw{n}.yml'] = job(f'ifw{n}', steps=[f'      - if: "{e}"\n        run: echo "DIFF::ifw{n}=ran"\n'])
    e = 'always() && ' + sx(21000 - 12)
    assert len(e) == 21000
    files['ifs21000.yml'] = job('ifs21000', steps=[f'      - if: "{e}"\n        run: echo "DIFF::ifs21000=ran"\n'])
    # job-level if: 20990 bare
    e = '!' + sx(20989, 'Q')
    files['jif20990.yml'] = job('jif20990', extra=f'    if: "{e}"\n')
    # B. depth as a whole value
    def nest_index(n):
        s = "github['sha']"
        for _ in range(n - 1):
            s = 'github[' + s + ']'
        return s + ' == null'
    def whole(key, e):
        return job(key, steps=[f'      - env:\n          X: ${{{{ {e} }}}}\n        run: echo "DIFF::{key}=$X"\n'])
    for n in (49, 50):
        files[f'wi{n}.yml'] = whole(f'wi{n}', nest_index(n))
        files[f'wn{n}.yml'] = whole(f'wn{n}', '!' * n + 'false')
        files[f'wp{n}.yml'] = whole(f'wp{n}', '(' * n + 'true' + ')' * n)
    files['wdot60.yml'] = whole('wdot60', 'github' + '.a' * 60 + ' == null')
    files['wand60.yml'] = whole('wand60', ' && '.join(['true'] * 61))
    # index with literal inner: [ at depth via toJSON()[...] mixes
    files['wif49.yml'] = whole('wif49', "format('{0}', " * 1 + nest_index(48) + ')')
    # C. YAML depth edge (matrix value)
    for D in (46, 47, 48, 49):
        k = D - 5
        v = '[' * k + '1' + ']' * k
        files[f'yd{D}.yml'] = job(f'yd{D}', f'    strategy:\n      matrix:\n        v: {v}\n').replace(
            'timeout-minutes: 2', 'timeout-minutes: 1')
    os.makedirs(w, exist_ok=True)
    for f, t in files.items():
        open(os.path.join(w, f), 'w', encoding='utf-8', newline='\n').write(t)
    print(len(files), 'files')


def gen_run1(d):
    w = os.path.join(d, '.github', 'workflows')
    files = {}
    U = 'on: push\n'
    # annotations
    files['ann.yml'] = (
        'name: ann\n' + U + 'jobs:\n'
        '  a1:\n    runs-on: ubuntu-latest\n    timeout-minutes: 2\n    steps:\n'
        '      - run: |\n          for i in $(seq 1 12); do echo "::error::e$i"; echo "::warning::w$i"; echo "::notice::n$i"; done\n'
        '          exit 1\n'
        '  a2:\n    runs-on: ubuntu-latest\n    timeout-minutes: 2\n    steps:\n'
        + ''.join(f'      - run: for i in $(seq 1 10); do echo "::warning::s{k}w$i"; done\n' for k in range(1, 7))
        + '  a3:\n    runs-on: ubuntu-latest\n    timeout-minutes: 2\n    steps:\n'
        '      - run: for i in 1 2 3; do echo "::error::a3e$i"; done\n')
    # step summary over 1 MiB
    sj = []
    for key, n in (('sum1', 1048577), ('sum2', 2 * 1048576)):
        sj.append(f'  {key}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 2\n    steps:\n'
                  f'      - id: s\n        shell: python\n        run: |\n          import os\n'
                  f"          open(os.environ['GITHUB_STEP_SUMMARY'], 'w').write('a' * ({n} - 1) + '\\n')\n"
                  f'      - if: always()\n        run: echo "DIFF::{key}=${{{{ steps.s.outcome }}}}"\n')
    files['sum.yml'] = 'name: sum\n' + U + 'jobs:\n' + ''.join(sj)
    # evaluation memory of sibling values
    mi = 1024 * 1024
    files['mem.yml'] = (
        'name: mem\n' + U + 'jobs:\n  m:\n    runs-on: ubuntu-latest\n    timeout-minutes: 4\n    steps:\n'
        '      - id: p\n        shell: python\n        run: |\n          import os\n'
        "          f = open(os.environ['GITHUB_OUTPUT'], 'a')\n"
        f"          f.write('a=A' + 'b' * ({3 * mi} - 2) + 'Z\\n')\n"
        f"          f.write('b=A' + 'c' * ({3 * mi} - 2) + 'Z\\n')\n"
        f"          f.write('c=A' + 'd' * ({2 * mi} - 2) + 'Z\\n')\n"
        '      - id: m1\n        continue-on-error: true\n        run: echo "${{ steps.p.outputs.a == steps.p.outputs.b }}"\n'
        '      - id: m2\n        continue-on-error: true\n        run: echo "${{ steps.p.outputs.c == steps.p.outputs.c }}"\n'
        "      - id: m3\n        continue-on-error: true\n        run: echo \"${{ contains(steps.p.outputs.a, 'Z') }}\"\n"
        "      - id: m4\n        continue-on-error: true\n        run: echo \"${{ startsWith(steps.p.outputs.a, 'A') && startsWith(steps.p.outputs.b, 'A') }}\"\n"
        "      - id: m5\n        continue-on-error: true\n        run: echo \"${{ format('{0}{1}', steps.p.outputs.c, steps.p.outputs.c) == '' }}\"\n"
        '      - if: always()\n        run: echo "DIFF::mem=${{ steps.m1.outcome }},${{ steps.m2.outcome }},${{ steps.m3.outcome }},${{ steps.m4.outcome }},${{ steps.m5.outcome }}"\n')
    # needs chain of 1000 jobs; the root is if: false
    ch = ['name: chain\n' + U + 'jobs:\n  j0:\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n']
    for i in range(1, 1000):
        ch.append(f'  j{i}:\n    needs: j{i-1}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n')
    ch.append('  last:\n    needs: j999\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n'
              '      - run: echo "DIFF::chain=${{ needs.j999.result }}"\n')
    files['chain.yml'] = ''.join(ch)
    # reusable call with 300 inputs of 400 chars
    ins = ''.join(f'      i{i}:\n        type: string\n        default: ""\n' for i in range(300))
    files['callee.yml'] = ('name: callee\non:\n  workflow_call:\n    inputs:\n' + ins +
                           'jobs:\n  c:\n    runs-on: ubuntu-latest\n    steps:\n'
                           '      - env:\n          A: ${{ inputs.i0 }}\n          B: ${{ inputs.i299 }}\n'
                           '        run: echo "DIFF::rin=${#A},${#B}"\n')
    withs = ''.join(f'      i{i}: "{"v" * 400}"\n' for i in range(300))
    files['rin.yml'] = 'name: rin\n' + U + 'jobs:\n  call:\n    uses: ./.github/workflows/callee.yml\n    with:\n' + withs
    os.makedirs(w, exist_ok=True)
    for f, t in files.items():
        open(os.path.join(w, f), 'w', encoding='utf-8', newline='\n').write(t)
    print(len(files), 'files')


def write(d, files):
    w = os.path.join(d, '.github', 'workflows')
    os.makedirs(w, exist_ok=True)
    for f, t in files.items():
        open(os.path.join(w, f), 'w', encoding='utf-8', newline='\n').write(t)
    print(len(files), 'files')


def gen_misc(d):
    E = '\U0001F600'
    files = {'ctrl.yml': job('ctrl')}
    for key, s in (('cgm200', E * 200), ('cge200', 'é' * 200), ('cgm199', E * 199 + 'a')):
        files[f'{key}.yml'] = job(key, f"    concurrency:\n      group: ${{{{ format('{{0}}', '{s}') }}}}\n")
    files['envm128.yml'] = job('envm128', f"    environment: ${{{{ format('{{0}}', '{E * 128}') }}}}\n")
    files['disp.yml'] = ('name: disp\non:\n  push:\n  workflow_dispatch:\n    inputs:\n      s:\n        type: string\n'
                         '        default: ""\njobs:\n  t:\n    if: github.event_name == \'workflow_dispatch\'\n'
                         '    runs-on: ubuntu-latest\n    steps:\n      - env:\n          S: ${{ inputs.s }}\n'
                         '        run: echo "DIFF::disp=${#S}"\n')
    write(d, files)


def gen_min_exprwrap(d):
    files = {'ctrl.yml': job('ctrl')}
    files['rt.yml'] = job('rt', steps=[f'      - run: |\n          # {"y" * 22000}\n          echo "DIFF::rt=${{{{ github.event_name }}}}"\n'])
    e = '!' + "startsWith('" + 'x' * (20986 - 20) + "', 'Q')"
    assert len(e) == 20986
    files['ifw.yml'] = job('ifw', steps=[f'      - if: "{e}"\n        run: echo "DIFF::ifw=ran"\n'])
    write(d, files)


def gen_min_exprdepth(d):
    files = {'ctrl.yml': job('ctrl')}
    def nest_index(n):
        s = "github['sha']"
        for _ in range(n - 1):
            s = 'github[' + s + ']'
        return s
    def whole(key, e):
        return job(key, steps=[f'      - env:\n          X: ${{{{ {e} }}}}\n        run: echo "DIFF::{key}=$X"\n'])
    files['idx50.yml'] = whole('idx50', nest_index(50))
    files['not50.yml'] = whole('not50', '!' * 50 + 'false')
    files['dot50.yml'] = whole('dot50', 'github' + '.a' * 50)
    files['idx49eq.yml'] = whole('idx49eq', nest_index(49) + ' == null')
    write(d, files)


def gen_min_yamldepth(d):
    files = {'ctrl.yml': job('ctrl')}
    k = 45
    files['yd50.yml'] = job('yd50', f'    strategy:\n      matrix:\n        v: {"[" * k}1{"]" * k}\n')
    write(d, files)


def gen_min_exprmem(d):
    mi = 1024 * 1024
    files = {'mem.yml': (
        'name: mem\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    timeout-minutes: 4\n    steps:\n'
        '      - id: p\n        shell: python\n        run: |\n          import os\n'
        "          f = open(os.environ['GITHUB_OUTPUT'], 'a')\n"
        f"          f.write('a=A' + 'b' * ({3 * mi} - 2) + 'Z\\n')\n"
        f"          f.write('b=A' + 'c' * ({3 * mi} - 2) + 'Z\\n')\n"
        '      - id: eq\n        continue-on-error: true\n        run: echo "${{ steps.p.outputs.a == steps.p.outputs.b }}"\n'
        '      - if: always()\n        run: echo "DIFF::eq=${{ steps.eq.outcome }}"\n')}
    write(d, files)


def gen_min_yamldepth2(d):
    files = {'ctrl.yml': job('ctrl')}
    k = 45
    files['yd50b.yml'] = '# qt-min-yamldepth2\n' + job('yd50b', f'    strategy:\n      matrix:\n        v: {"[" * k}1{"]" * k}\n')
    m = 44
    files['ydm50b.yml'] = '# qt-min-yamldepth2\n' + job('ydm50b', f'    strategy:\n      matrix:\n        v: [{"{a: " * m}1{"}" * m}]\n')
    write(d, files)


def gen_cg(d):
    E = '\U0001F600'
    files = {'ctrl.yml': job('ctrl')}
    cases = {'m100': E * 100, 'm101': E * 101, 'm133': E * 133, 'm134': E * 134, 'm150': E * 150,
             'e300': 'é' * 300, 'e399': 'é' * 399, 'c133': '中' * 133, 'c134': '中' * 134, 'c200': '中' * 200,
             'a399': 'a' * 399, 'a400': 'a' * 400}
    for key, s in cases.items():
        files[f'cg{key}.yml'] = job(f'cg{key}', f"    concurrency:\n      group: ${{{{ format('{{0}}', '{s}') }}}}\n")
    write(d, files)


def gen_min_cgroup(d):
    E = '\U0001F600'
    files = {'ctrl.yml': job('ctrl')}
    for key, s in (('x400', 'a' * 400), ('x401', 'a' * 401), ('xm101', E * 101), ('xe201', 'é' * 201)):
        files[f'{key}.yml'] = job(key, f"    concurrency:\n      group: ${{{{ format('{{0}}', '{s}') }}}}\n")
    for key, s in (('l401', 'a' * 401), ('le201', 'é' * 201)):
        files[f'{key}.yml'] = job(key, f"    concurrency:\n      group: {s}\n")
    write(d, files)


def gen_min_dispsize(d):
    files = {'disp.yml': (
        'name: disp\non:\n  push:\n  workflow_dispatch:\n    inputs:\n      s:\n        type: string\n'
        '        default: ""\njobs:\n  t:\n    if: github.event_name == \'workflow_dispatch\'\n'
        '    runs-on: ubuntu-latest\n    steps:\n'
        "      - run: echo \"DIFF::disp=${{ startsWith(inputs.s, '\U0001F600') }}\"\n")}
    write(d, files)


GENS = {'qt-load1': gen_load1, 'qt-min-cgroup': gen_min_cgroup, 'qt-min-dispsize': gen_min_dispsize,
        'qt-min-yamldepth2': gen_min_yamldepth2, 'qt-cg': gen_cg, 'qt-load2': gen_load2, 'qt-run1': gen_run1, 'qt-misc': gen_misc,
        'qt-min-exprwrap': gen_min_exprwrap, 'qt-min-exprdepth': gen_min_exprdepth,
        'qt-min-yamldepth': gen_min_yamldepth, 'qt-min-exprmem': gen_min_exprmem}

if __name__ == '__main__':
    name = sys.argv[1]
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(d)
    GENS[name](d)
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
