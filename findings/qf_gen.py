"""QF: generate fixtures/qf-fuzz1 (one YAML-reader case per workflow file).

  python findings/qf_gen.py [fixture-name]
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = sys.argv[1] if len(sys.argv) > 1 else 'qf-fuzz1'
H = 'h() { printf %s "$1" | od -An -tx1 | tr -d " \\n"; }; '


def head(name):
    return f'name: {name}\non: push\njobs:\n'


def job(body, env=None, jid='t'):
    s = f'  {jid}:\n    runs-on: ubuntu-latest\n'
    if env:
        s += '    env:\n' + ''.join(f'      {l}\n' for l in env)
    s += '    steps:\n' + body
    return s


def run(cmd):
    return f"      - run: '{H}{cmd}'\n"


CASES = {}

# anchors defined twice
CASES['a01'] = head('a01') + job(run('echo "DIFF::a01=$A|$B|$C|$D"'),
                                 ['A: &x one', 'B: *x', 'C: &x two', 'D: *x'])
CASES['a02'] = head('a02') + job(run('echo "DIFF::a02=$A|$B|$C|$D|$E|$F"'),
                                 ['A: &x 0x10', 'B: *x', 'C: &x 1.50', 'D: *x', 'E: &x TRUE', 'F: *x'])
CASES['a03'] = (head('a03') + '  a:\n    runs-on: ubuntu-latest\n    steps: &s\n'
                '      - run: echo "DIFF::a03_${{ github.job }}=one"\n'
                '  b:\n    runs-on: ubuntu-latest\n    steps: &s\n'
                '      - run: echo "DIFF::a03_${{ github.job }}=two"\n'
                '  c:\n    runs-on: ubuntu-latest\n    steps: *s\n')
CASES['a04'] = (head('a04') + '  t:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n'
                '        v: [&m 0x1F]\n    env:\n      A: *m\n      B: &m 0o17\n      C: *m\n'
                '    steps:\n' + run('echo "DIFF::a04=$A|$B|$C|${{ toJSON(matrix.v) }}"'))
# recursive / forward aliases (local check first)
CASES['r01'] = head('r01') + job(run('echo "DIFF::r01=ran"'), ['X: &r [*r]'])
CASES['r02'] = (head('r02') + '  t:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n'
                '        v: &r [1, *r]\n    steps:\n' + run('echo "DIFF::r02=ran"'))
CASES['r03'] = head('r03') + job(run('echo "DIFF::r03=$A|$B"'), ['B: *x', 'A: &x one'])
CASES['r04'] = (head('r04') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                '      - &s\n        run: echo "DIFF::r04=ran"\n        with: *s\n')
# non-specific tag
CASES['g01'] = head('g01') + job(run('echo "DIFF::g01=$A|$B|$C|$D"'),
                                 ['A: ! 1_0', 'B: ! 1_0.5', 'C: ! 2001-12-14', 'D: ! .5'])
CASES['g02'] = head('g02') + job(run('echo "DIFF::g02=$A"'), ['A: ! 0b11'])
CASES['g03'] = head('g03') + job(run('echo "DIFF::g03=$A|$B"'), ['A: ! "0x10"', "B: ! 'TRUE'"])
CASES['g04'] = head('g04') + job(run('echo "DIFF::g04=[$A]"'), ['A: ! ~'])
CASES['g05'] = head('g05') + job(run('echo "DIFF::g05=$A|$B|$C"'), ['A: !!str', 'B: !!null', 'C: !!str ~'])
# typed ids
CASES['i01'] = (head('i01') + '  True:\n    runs-on: ubuntu-latest\n    outputs: {o: x}\n    steps:\n'
                + run('echo "DIFF::i01_j1=${{ github.job }}"')
                + '  .inf:\n    needs: [true]\n    runs-on: ubuntu-latest\n    steps:\n'
                + run('echo "DIFF::i01_j2=${{ github.job }}|${{ needs.true.result }}|${{ needs.true.outputs.o }}|${{ toJSON(needs) }}"'))
CASES['i02'] = (head('i02') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                '      - id: True\n        run: echo "o=1" >> "$GITHUB_OUTPUT"\n'
                '      - id: .inf\n        run: echo "o=2" >> "$GITHUB_OUTPUT"\n'
                + run('echo "DIFF::i02=${{ steps.true.outputs.o }}|${{ steps.Infinity.outputs.o }}|${{ join(steps.*.outputs.o, \'\',\'\') }}"'))
CASES['i03'] = (head('i03') + '  .NaN:\n    runs-on: ubuntu-latest\n    steps:\n'
                + run('echo "DIFF::i03=${{ github.job }}"'))
# flow forms
CASES['f01'] = (head('f01') + '  t:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n'
                "        v: [[k: one, 'x: y', {a: 1}, \"q\":r]]\n    steps:\n"
                + run('echo "DIFF::f01=${{ toJSON(matrix.v) }}"'))
CASES['f02'] = (head('f02') + '  t:\n    runs-on: ubuntu-latest\n    steps: [run: echo "DIFF::f02=ran"]\n')
CASES['f03'] = (head('f03') + '  t:\n    runs-on: ubuntu-latest\n    env: {"A":one, "B":"two", "C":0x10}\n'
                '    steps:\n' + run('echo "DIFF::f03=$A|$B|$C"'))
CASES['f04'] = 'name: f04\non: push\njobs: ~\n'
CASES['f05'] = 'name: f05\non: push\njobs: []\n'
CASES['f06'] = head('f06') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: [echo a]\n'
CASES['f07'] = head('f07') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: {echo: a}\n'
# escapes
CASES['e01'] = head('e01') + job(
    run('echo "DIFF::e01_1=$(h "$E1")"; echo "DIFF::e01_2=$(h "$E2")"; echo "DIFF::e01_3=$(h "$E3")"; '
        'echo "DIFF::e01_4=$(h "$E4")"; echo "DIFF::e01_5=$(h "$E5")"'),
    [r'E1: "\a\b\t\v\f\e"', r'E2: "\x41\x7f\u00e9\U0001F600"', r'E3: "\N\_\L\P"', r'E4: "a\ b\"c\\d"',
     "E5: 'it''s'"])

# U+FEFF in the middle of the file
FE = '\ufeff'
CASES['b01'] = head('b01') + f'# a{FE}b\n' + job(run('echo "DIFF::b01=ran"'))
CASES['b02'] = head('b02') + job(run('echo "DIFF::b02=$(h "$A")"'), [f'A: "x{FE}y"'])
CASES['b03'] = head('b03') + job(run('echo "DIFF::b03=$(h "$A")"'), [f'A: x{FE}y'])
CASES['b04'] = (head('b04') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                f'      - run: |\n          echo "DIFF::b04=$(printf %s "x{FE}y" | od -An -tx1 | tr -d \' \\n\')"\n')
CASES['b05'] = (f'name: b05\non: push\n{FE}env:\n  A: one\njobs:\n'
                + job(run('echo "DIFF::b05=$A|${{ toJSON(env) }}"')))
CASES['b06'] = head('b06') + job(run('echo "DIFF::b06=$(h "$A")"'), [f"A: '{FE}x'"])

# implicit key length: UTF-16 units vs code points
EMO = '\U0001F600'
CASES['k01'] = head('k01') + job(run('echo "DIFF::k01=ran"'), [EMO * 600 + ': v'])
CASES['k02'] = head('k02') + job(run('echo "DIFF::k02=ran"'), [EMO * 500 + ': v'])
CASES['k03'] = head('k03') + job(run('echo "DIFF::k03=ran"'), ['"' + EMO * 600 + '": v'])
CASES['k04'] = head('k04') + job(run('echo "DIFF::k04=ran"'), ['\u00e9' * 1000 + ': v'])
CASES['k05'] = head('k05') + job(run('echo "DIFF::k05=ran"'), ['K' + EMO * 511 + 'k: v'])  # 1024 units

# if: alias of a literal anchored in env
CASES['l01'] = ("name: l01\non: push\nenv:\n  C: &c ${{ 'false' }}\njobs:\n"
                '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                '      - if: *c\n        run: echo "DIFF::l01_s1=ran"\n'
                + run('echo "DIFF::l01_c=$C"'))
CASES['l02'] = (head('l02') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                "      - if: &c ${{ 'false' }}\n        run: echo \"DIFF::l02_s1=ran\"\n"
                '      - if: *c\n        run: echo "DIFF::l02_s2=ran"\n'
                + run('echo "DIFF::l02_end=ran"'))

# end of file
CASES['z01'] = (head('z01') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                + run('echo "DIFF::z01=$(h "$A")"') + '    env:\n      A: |+\n        x\n\n\n')
CASES['z02'] = (head('z02') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                + run('echo "DIFF::z02=$(h "$A")"') + '    env:\n      A: |\n        x')
CASES['z03'] = (head('z03') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                + run('echo "DIFF::z03=$(h "$A")"') + '    env:\n      A: |+\n        x\n  \n          \n')
CASES['z04'] = (head('z04') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
                + run('echo "DIFF::z04=$(h "$A")"') + '    env:\n      A: >+\n        x\n\n        y\n\n')
CASES['z05'] = head('z05') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::z05=ran"'

# empty files
CASES['m01'] = '   \n\n  \n'
CASES['m02'] = FE
CASES['m03'] = '---\n'
CASES['m04'] = '# only a comment\n'


def pad(base, total):
    """base + comment lines to exactly total bytes (UTF-8)."""
    b = base.encode('utf-8')
    rest = total - len(b)
    lines = []
    while rest > 0:
        n = min(rest, 1000)
        if n == 1:
            lines.append(b'\n')
        else:
            lines.append(b'#' + b'p' * (n - 2) + b'\n')
        rest -= n
    out = b + b''.join(lines)
    assert len(out) == total, (len(out), total)
    return out


def main():
    d = os.path.join(ROOT, 'fixtures', NAME)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    for f in os.listdir(wd):
        os.remove(os.path.join(wd, f))
    for k, v in CASES.items():
        with open(os.path.join(wd, k + '.yml'), 'wb') as fh:
            fh.write(v.encode('utf-8'))
    # size boundary: 500 KB = 512000 bytes?
    for k, total in (('s01', 500001), ('s02', 512000), ('s03', 512001)):
        base = head(k) + job(run(f'echo "DIFF::{k}=ran"'))
        with open(os.path.join(wd, k + '.yml'), 'wb') as fh:
            fh.write(pad(base, total))
    # UTF-16 LE: 300 KB of text, 600 KB of bytes
    base = head('s04') + job(run('echo "DIFF::s04=ran"'))
    txt = pad(base, 300000).decode('utf-8')
    with open(os.path.join(wd, 's04.yml'), 'wb') as fh:
        fh.write(b'\xff\xfe' + txt.encode('utf-16-le'))
    # small first document, large later document
    base = head('s05') + job(run('echo "DIFF::s05=ran"')) + '---\n'
    with open(os.path.join(wd, 's05.yml'), 'wb') as fh:
        fh.write(pad(base, 600000))
    open(os.path.join(d, 'README.md'), 'w').write('QF: YAML reader corners, one case per workflow file.\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
    print(len(os.listdir(wd)), 'files')



# ---- round 2 (qf-fuzz2) ----
def alias_steps(name, n, k):
    """job big (if: false): one uses: step with n with: keys, then k aliases of it."""
    w = ''.join(f'          k{i}: v{i}\n' for i in range(n))
    s = (head(name) + '  big:\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n'
         '      - &s\n        uses: ./a\n        with:\n' + w
         + ''.join('      - *s\n' for _ in range(k))
         + '  t:\n    runs-on: ubuntu-latest\n    steps:\n' + run(f'echo "DIFF::{name}=ran"'))
    return s


def alias_bytes(name, size, k):
    s = (head(name) + '  big:\n    if: false\n    runs-on: ubuntu-latest\n    env:\n'
         f'      A0: &b {"x" * size}\n' + ''.join(f'      A{i}: *b\n' for i in range(1, k + 1))
         + '    steps:\n      - run: echo big\n'
         + '  t:\n    runs-on: ubuntu-latest\n    steps:\n' + run(f'echo "DIFF::{name}=ran"'))
    return s


CASES2 = {
    'x01': alias_steps('x01', 100, 230),
    'x02': alias_steps('x02', 100, 150),
    'x03': alias_steps('x03', 120, 195),
    'y01': alias_bytes('y01', 100000, 20),
    'y02': alias_bytes('y02', 100000, 60),
    'y03': alias_bytes('y03', 100000, 150),
    'y04': alias_bytes('y04', 100000, 400),
    'l03': (head('l03') + '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
            "      - if: &c ${{ '-Infinity' }}\n        run: echo \"DIFF::l03_s1=ran\"\n"
            '      - env:\n          E: *c\n        run: echo "DIFF::l03_e=$E"\n'),
    'p01': (head('p01') + '  t:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n'
            "        v: [[k: one, 'x: y', {a: 1}, \"q\":r]]\n    steps:\n"
            '      - env:\n          J: ${{ toJSON(matrix.v) }}\n'
            '        run: echo "DIFF::p01=$(printf %s "$J" | tr -d \' \\n\')"\n'),
    'p02': (head('p02') + '  True:\n    runs-on: ubuntu-latest\n    outputs: {o: x}\n    steps:\n'
            + run('echo "DIFF::p02_j1=${{ github.job }}"')
            + '  .inf:\n    needs: [true]\n    runs-on: ubuntu-latest\n    steps:\n'
            '      - env:\n          J: ${{ toJSON(needs) }}\n'
            '        run: echo "DIFF::p02_j2=$(printf %s "$J" | tr -d \' \\n\')"\n'),
    'p03': (head('p03') + '  t:\n    runs-on: ubuntu-latest\n    env:\n'
            "      ${{ format('K_{0}', 'X') }}: v1\n"
            "      \"${{ github.job }}_Y\": v2\n    steps:\n"
            '      - env:\n          J: ${{ toJSON(env) }}\n'
            '        run: echo "DIFF::p03=$(printf %s "$J" | tr -d \' \\n\')"\n'),
}


def main2(name='qf-fuzz2'):
    d = os.path.join(ROOT, 'fixtures', name)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    os.makedirs(os.path.join(d, 'a'), exist_ok=True)
    open(os.path.join(d, 'a', 'action.yml'), 'w').write(
        "name: a\nruns:\n  using: composite\n  steps:\n    - run: echo a\n      shell: bash\n")
    for f in os.listdir(wd):
        os.remove(os.path.join(wd, f))
    for k, v in CASES2.items():
        with open(os.path.join(wd, k + '.yml'), 'wb') as fh:
            fh.write(v.encode('utf-8'))
    open(os.path.join(d, 'README.md'), 'w').write('QF round 2: alias expansion limits.\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
    print(len(os.listdir(wd)), 'files')


# ---- round 3 (qf-fuzz3): typed-field rules through an alias ----
def typed_alias(name, anchor, field, matrix=False):
    """workflow env E: &t <anchor>; job (or step / strategy) <field>: *t."""
    s = f'name: {name}\non: push\nenv:\n  E: &t {anchor}\njobs:\n  t:\n    runs-on: ubuntu-latest\n'
    if field == 'job-timeout':
        s += '    timeout-minutes: *t\n'
    elif field == 'job-coe':
        s += '    continue-on-error: *t\n'
    elif field == 'max-parallel':
        s += '    strategy:\n      max-parallel: *t\n      matrix:\n        v: [1, 2]\n'
    elif field == 'fail-fast':
        s += '    strategy:\n      fail-fast: *t\n      matrix:\n        v: [1, 2]\n'
    elif field == 'cancel':
        s += '    concurrency:\n      group: qf-${{ github.run_id }}\n      cancel-in-progress: *t\n'
    s += '    steps:\n'
    if field == 'step-timeout':
        s += '      - timeout-minutes: *t\n        run: echo step\n'
    if field == 'step-coe':
        s += '      - continue-on-error: *t\n        run: echo step\n'
    s += f'      - run: echo "DIFF::{name}=ran $E"\n'
    return s


CASES3 = {
    'n01': typed_alias('n01', '1_0', 'job-timeout'),
    'n02': typed_alias('n02', '1_0', 'max-parallel'),
    'n03': typed_alias('n03', '0x_10', 'step-timeout'),
    'n04': typed_alias('n04', '.inf', 'job-timeout'),
    'n05': typed_alias('n05', 'yes', 'step-coe'),
    'n06': typed_alias('n06', 'on', 'job-coe'),
    'n07': typed_alias('n07', 'on', 'fail-fast'),
    'n08': typed_alias('n08', 'off', 'cancel'),
    'n09': typed_alias('n09', '1_0.5', 'step-timeout'),
    'n10': typed_alias('n10', "${{ 'true' }}", 'step-coe'),
    'n11': (head('n11') + '  t:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n        v: [&m 1_0]\n'
            '    timeout-minutes: *m\n    steps:\n      - run: echo "DIFF::n11=ran ${{ matrix.v }}"\n'),
    'n12': typed_alias('n12', '1_0', 'cancel').replace('cancel-in-progress: *t', 'cancel-in-progress: false')
           .replace('group: qf-${{ github.run_id }}', 'group: *t'),
}


def main3(name='qf-fuzz3'):
    d = os.path.join(ROOT, 'fixtures', name)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd, exist_ok=True)
    for f in os.listdir(wd):
        os.remove(os.path.join(wd, f))
    for k, v in CASES3.items():
        with open(os.path.join(wd, k + '.yml'), 'wb') as fh:
            fh.write(v.encode('utf-8'))
    open(os.path.join(d, 'README.md'), 'w').write('QF round 3: typed-field rules through an alias.\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
    print(len(os.listdir(wd)), 'files')


if __name__ == '__main__':
    {'qf-fuzz2': main2, 'qf-fuzz3': main3}.get(NAME, main)()
