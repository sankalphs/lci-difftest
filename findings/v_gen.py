"""Generate the v-* fixtures (limits and large inputs). Run: python findings/v_gen.py [names...]"""
import json
import os
import shutil
import sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures')

CALC = '''def add(a, b):
    return a + b


def mean(xs):
    return sum(xs) // len(xs)  # planted bug: integer division
'''
TEST_OK = '''import unittest
from calc import add


class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)


if __name__ == "__main__":
    unittest.main()
'''
TEST_BAD = '''import unittest
from calc import mean


class T(unittest.TestCase):
    def test_mean(self):
        self.assertEqual(mean([1, 2]), 1.5)


if __name__ == "__main__":
    unittest.main()
'''
TESTS_YML = '''name: tests
on: push
jobs:
  green:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - run: python -m unittest -v test_ok
  red:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - name: planted failing test
        run: python -m unittest -v test_bad
'''

OS_MATRIX = '''    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
'''

SIDE = '''  side:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::side=ran"
  after:
    needs: [m]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::m_result=${{ needs.m.result }}"
'''


def flow(seq):
    return '[' + ', '.join(str(x) for x in seq) + ']'


def write(name, files, cfg=None):
    d = os.path.join(ROOT, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    base = {'calc.py': CALC, 'test_ok.py': TEST_OK, 'test_bad.py': TEST_BAD,
            '.github/workflows/tests.yml': TESTS_YML}
    base.update(files)
    for p, c in base.items():
        fp = os.path.join(d, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, 'w', encoding='utf-8', newline='\n') as f:
            f.write(c)
    if cfg:
        with open(os.path.join(d, 'difftest.json'), 'w') as f:
            json.dump(cfg, f, indent=1)


def matrix_job(matrix_lines, extra=''):
    return ('name: over\non: push\njobs:\n  m:\n' + extra + '    strategy:\n      fail-fast: false\n'
            '      matrix:\n' + matrix_lines + '    runs-on: ubuntu-latest\n    steps:\n'
            '      - run: echo "DIFF::leg=ok"\n' + SIDE)


F = {}

# --- matrix -------------------------------------------------------------
# 16 x 17 = 272, exclude b=17 -> 256 legs (just under; counts after exclude)
F['v-mx256'] = {'.github/workflows/big.yml': matrix_job(
    f'        a: {flow(range(1, 17))}\n        b: {flow(range(1, 18))}\n        exclude:\n          - b: 17\n')}
F['v-mx257'] = {'.github/workflows/over.yml': matrix_job(f'        x: {flow(range(1, 258))}\n')}
F['v-mxinc257'] = {'.github/workflows/over.yml': matrix_job(
    '        include:\n' + ''.join(f'          - x: {i}\n' for i in range(1, 258)))}
F['v-mxadd257'] = {'.github/workflows/over.yml': matrix_job(
    f'        a: {flow(range(1, 17))}\n        b: {flow(range(1, 17))}\n        include:\n          - a: 99\n            b: 99\n')}
F['v-mxlit257'] = {'.github/workflows/over.yml': (
    'name: over\non: push\njobs:\n  m:\n    strategy:\n      fail-fast: false\n'
    "      matrix: ${{ fromJSON('{\"x\":" + flow(range(1, 258)) + "}') }}\n"
    '    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::leg=ok"\n' + SIDE)}
F['v-mxdyn257'] = {'.github/workflows/over.yml': (
    'name: over\non: push\njobs:\n  gen:\n    runs-on: ubuntu-latest\n    outputs:\n      m: ${{ steps.g.outputs.m }}\n'
    '    steps:\n      - id: g\n        run: python3 -c "import json,os;open(os.environ[\'GITHUB_OUTPUT\'],\'a\').write(\'m=\'+json.dumps({\'x\':list(range(1,258))})+\'\\n\')"\n'
    '  m:\n    needs: gen\n    strategy:\n      fail-fast: false\n      matrix: ${{ fromJSON(needs.gen.outputs.m) }}\n'
    '    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::leg=ok"\n' + SIDE)}
F['v-mxiff'] = {'.github/workflows/over.yml': matrix_job(f'        x: {flow(range(1, 258))}\n', extra='    if: false\n')}

# --- outputs, env, expression size (run time) -----------------------------
PY_OUT = 'python -c "import os;open(os.environ[\'GITHUB_OUTPUT\'],\'a\').write(\'{k}=A\'+\'a\'*({n}-3)+\'aZ\\n\')"'
PY_ENV = 'python -c "import os;open(os.environ[\'GITHUB_ENV\'],\'a\').write(\'BIGV=A\'+\'a\'*({n}-3)+\'aZ\\n\')"'


def probes(ref, title):
    """Steps that check a big value without passing it through env."""
    return (f'      - name: {title} empty\n        if: always()\n        continue-on-error: true\n'
            f'        run: echo "DIFF::{title}_empty=${{{{ {ref} == \'\' }}}}"\n'
            f'      - name: {title} ends\n        if: always()\n        continue-on-error: true\n'
            f'        run: echo "DIFF::{title}_ends=${{{{ endsWith({ref}, \'aZ\') }}}} start=${{{{ startsWith({ref}, \'Aa\') }}}}"\n'
            f'      - name: {title} wc\n        if: always()\n        continue-on-error: true\n        shell: bash\n'
            f'        run: |\n          cat > v.txt <<\'EOF_V\'\n          ${{{{ {ref} }}}}\n          EOF_V\n'
            f'          echo "DIFF::{title}_wc=$(tr -d \'\\r\\n\' < v.txt | wc -c | tr -d \' \')"\n')


jobs = []
sizes = {'o900k': [900000], 'o1040k': [1040000], 'o1100k': [1100000], 'o2x600k': [600000, 600000]}
for j, ns in sizes.items():
    outs = ''.join(f'      v{i}: ${{{{ steps.p.outputs.v{i} }}}}\n' for i in range(len(ns)))
    cmds = ''.join('          ' + PY_OUT.format(k=f'v{i}', n=n) + '\n' for i, n in enumerate(ns))
    jobs.append(f'  {j}:\n' + OS_MATRIX + '    outputs:\n' + outs + '    steps:\n'
                f'      - id: p\n        shell: bash\n        run: |\n{cmds}'
                f'      - run: echo "DIFF::{j}_step_ends=${{{{ endsWith(steps.p.outputs.v0, \'aZ\') }}}}"\n')
    jobs.append(f'  c_{j}:\n    needs: {j}\n    if: always()\n' + OS_MATRIX + '    steps:\n'
                f'      - run: echo "DIFF::{j}_result=${{{{ needs.{j}.result }}}}"\n'
                + probes(f'needs.{j}.outputs.v0', j + 'v0')
                + (probes(f'needs.{j}.outputs.v1', j + 'v1') if len(ns) > 1 else ''))
# step output of 2 MB inside one job
jobs.append('  s2m:\n' + OS_MATRIX + '    steps:\n      - id: p\n        shell: bash\n        run: '
            + PY_OUT.format(k='v', n=2000000) + '\n' + probes('steps.p.outputs.v', 's2m'))
# GITHUB_ENV values; the next step gets them in its environment
for j, n in {'e30k': 30000, 'e33k': 33000, 'e100k': 100000, 'e140k': 140000}.items():
    jobs.append(f'  {j}:\n' + OS_MATRIX + '    steps:\n      - shell: bash\n        run: |\n'
                '          getconf ARG_MAX || true\n          ulimit -s || true\n'
                f'          {PY_ENV.format(n=n)}\n'
                f'      - name: next bash\n        id: nb\n        continue-on-error: true\n        shell: bash\n        run: echo "DIFF::{j}_bash_len=${{#BIGV}}"\n'
                f'      - name: next python\n        if: always()\n        continue-on-error: true\n        shell: python\n'
                f'        run: import os; print("DIFF::{j}_py_len=%d" % len(os.environ.get("BIGV", "")))\n'
                f'      - name: env ctx\n        if: always()\n        continue-on-error: true\n        shell: python\n'
                f'        run: print("DIFF::{j}_ctx_ends=${{{{ endsWith(env.BIGV, \'aZ\') }}}}")\n'
                f'      - if: always()\n        run: echo "DIFF::{j}_nb=${{{{ steps.nb.outcome }}}}"\n        shell: bash\n')
# minimal: thresholds of the job-outputs limit and of the template (run:) size limit
def min_sizes():
    out_sizes = [300000, 500000, 520000, 530000]
    tpl_sizes = [500000, 520000, 530000, 1000000, 1100000]
    y = 'name: sizes\non: push\njobs:\n'
    for n in out_sizes:
        y += (f'  o{n}:\n    runs-on: ubuntu-latest\n    outputs:\n      v: ${{{{ steps.p.outputs.v }}}}\n    steps:\n'
              f'      - id: p\n        run: {PY_OUT.format(k="v", n=n)}\n')
    y += ('  c:\n    needs: [' + ', '.join(f'o{n}' for n in out_sizes) + ']\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n'
          + ''.join(f'      - run: echo "DIFF::o{n}=${{{{ needs.o{n}.result }}}} empty=${{{{ needs.o{n}.outputs.v == \'\' }}}}"\n'
                    for n in out_sizes))
    y += '  t:\n    runs-on: ubuntu-latest\n    steps:\n'
    for n in tpl_sizes:
        y += (f'      - id: p{n}\n        run: {PY_OUT.format(k="v", n=n)}\n'
              f'      - id: t{n}\n        continue-on-error: true\n        run: |\n'
              f'          cat > v.txt <<\'EOF_V\'\n          ${{{{ steps.p{n}.outputs.v }}}}\n          EOF_V\n'
              f'          echo "len $(wc -c < v.txt)"\n'
              f'      - if: always()\n        run: echo "DIFF::t{n}=${{{{ steps.t{n}.outcome }}}}"\n')
    return y


F['v-min-sizes'] = {'.github/workflows/sizes.yml': min_sizes()}


def min_total():
    y = 'name: total\non: push\njobs:\n'
    for j, n in (('t2x250k', 250000), ('t2x300k', 300000)):
        y += (f'  {j}:\n    runs-on: ubuntu-latest\n    outputs:\n      v0: ${{{{ steps.p.outputs.v0 }}}}\n      v1: ${{{{ steps.p.outputs.v1 }}}}\n'
              f'    steps:\n      - id: p\n        run: |\n          {PY_OUT.format(k="v0", n=n)}\n          {PY_OUT.format(k="v1", n=n)}\n')
    y += ('  c:\n    needs: [t2x250k, t2x300k]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n'
          + ''.join(f'      - run: echo "DIFF::{j}=${{{{ needs.{j}.result }}}} empty=${{{{ needs.{j}.outputs.v0 == \'\' }}}}"\n'
                    for j in ('t2x250k', 't2x300k')))
    return y


F['v-min-total'] = {'.github/workflows/total.yml': min_total()}
F['v-sid100'] = {'.github/workflows/x.yml': (
    f'name: sid\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    steps:\n      - id: {"s" * 100}\n        run: echo hi\n' + SIDE)}
F['v-needcyc'] = {'.github/workflows/x.yml': (
    'name: cyc\non: push\njobs:\n  a:\n    needs: [b]\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo a\n'
    '  b:\n    needs: [a]\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo b\n'
    '  m:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo m\n' + SIDE)}

# expression results: format() doubling a step output
for j, n in {'x400k': 400000, 'x600k': 600000}.items():
    jobs.append(f'  {j}:\n' + OS_MATRIX + '    steps:\n      - id: p\n        shell: bash\n        run: '
                + PY_OUT.format(k='v', n=n) + '\n'
                f'      - continue-on-error: true\n        run: echo "DIFF::{j}_fmt=${{{{ endsWith(format(\'{{0}}{{0}}\', steps.p.outputs.v), \'aZ\') }}}}"\n'
                f'      - continue-on-error: true\n        if: always()\n        run: echo "DIFF::{j}_json=${{{{ endsWith(toJSON(steps), \'}}\') }}}}"\n'
                f'      - if: always()\n        run: echo "DIFF::{j}_done=1"\n')
F['v-jobout'] = {'.github/workflows/big.yml': 'name: big\non: push\njobs:\n' + ''.join(jobs)}

# --- expression text length and depth (load time) ------------------------
def expr_len_wf(total):
    # ${{ format('{0}', 'aaa') }}: the expression text between ${{ and }}
    pad = total - len(" format('{0}', '') ")
    e = "${{ format('{0}', '" + 'a' * pad + "') }}"
    return ('name: exprlen\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    steps:\n'
            f'      - env:\n          V: "{e}"\n        run: echo "DIFF::len=${{#V}}"\n' + SIDE)


def expr_depth_wf(depth):
    e = '${{ ' + '(' * depth + '1' + ')' * depth + ' == 1 }}'
    return ('name: exprdepth\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    steps:\n'
            f'      - run: echo "DIFF::eq={e}"\n' + SIDE)


F['v-xlen20k'] = {'.github/workflows/x.yml': expr_len_wf(20990)}
F['v-xlen21k'] = {'.github/workflows/x.yml': expr_len_wf(21010)}
F['v-xdep48'] = {'.github/workflows/x.yml': expr_depth_wf(48)}
F['v-xdep52'] = {'.github/workflows/x.yml': expr_depth_wf(52)}


def expr_fn_wf(depth):
    e = '${{ ' + "format('{0}', " * depth + "'z'" + ')' * depth + ' }}'
    return ('name: exprfn\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    steps:\n'
            f'      - run: echo "DIFF::fn={e}"\n' + SIDE)


F['v-xfn48'] = {'.github/workflows/x.yml': expr_fn_wf(48)}
F['v-xfn52'] = {'.github/workflows/x.yml': expr_fn_wf(52)}

# --- workflow file size (500 KB) -------------------------------------------
def big_file_wf(target):
    head = ('name: size\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    steps:\n'
            '      - run: |\n')
    tail = '          echo "DIFF::ran=1"\n' + SIDE
    line = '          : ' + 'x' * 100 + '\n'
    body = ''
    while len(head) + len(body) + len(tail) + len(line) <= target:
        body += line
    body += '          : ' + 'y' * max(0, target - len(head) - len(body) - len(tail) - 13) + '\n'
    return head + body + tail


F['v-size70k'] = {'.github/workflows/size.yml': big_file_wf(70 * 1024)}
F['v-size490k'] = {'.github/workflows/size.yml': big_file_wf(490 * 1000)}
F['v-size520k'] = {'.github/workflows/size.yml': big_file_wf(520 * 1024)}

# --- names and ids ------------------------------------------------------------
LONG_NAME = 'N' * 60 + '-' + 'n' * 89  # 150 chars
names_jobs = (
    'name: names\non: push\njobs:\n'
    f'  {"j" * 99}:\n    name: {LONG_NAME}\n    runs-on: ubuntu-latest\n    steps:\n'
    f'      - id: {"s" * 99}\n        name: {"S" * 150}\n        run: echo "DIFF::s=${{{{ job.status }}}}"\n'
    f'      - run: echo "DIFF::sid=${{{{ steps.{"s" * 99}.outcome }}}}"\n'
    '  c512:\n    runs-on: ubuntu-latest\n    steps:\n'
    f'      - uses: actions/cache@v4\n        id: c\n        with:\n          path: calc.py\n          key: {"k" * 512}\n'
    '      - if: always()\n        run: echo "DIFF::c512=${{ steps.c.outcome }}"\n'
    '  c513:\n    runs-on: ubuntu-latest\n    steps:\n'
    f'      - uses: actions/cache@v4\n        id: c\n        continue-on-error: true\n        with:\n          path: calc.py\n          key: {"k" * 513}\n'
    '      - if: always()\n        run: echo "DIFF::c513=${{ steps.c.outcome }}"\n'
)
for n in (256, 300, 1024):
    names_jobs += (f'  a{n}:\n    runs-on: ubuntu-latest\n    steps:\n'
                   '      - uses: actions/checkout@v4\n'
                   f'      - uses: actions/upload-artifact@v4\n        id: u\n        continue-on-error: true\n'
                   f'        with:\n          name: {"a" * n}\n          path: calc.py\n'
                   f'      - if: always()\n        run: echo "DIFF::a{n}=${{{{ steps.u.outcome }}}}"\n')
F['v-names'] = {'.github/workflows/names.yml': names_jobs}
F['v-id100'] = {'.github/workflows/x.yml': (
    f'name: id\non: push\njobs:\n  m:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n'
    f'  {"j" * 100}:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n' + SIDE)}
F['v-needself'] = {'.github/workflows/x.yml': (
    'name: needs\non: push\njobs:\n  m:\n    needs: [m]\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n' + SIDE)}

# --- reusable workflows --------------------------------------------------------
LEAF = 'on: workflow_call\njobs:\n  leaf:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::leaf=ran"\n'


def chain(levels):
    """caller + (levels-1) reusable workflows."""
    files = {}
    n = levels - 1
    files['.github/workflows/chain.yml'] = ('name: chain\non: push\njobs:\n  m:\n    uses: ./.github/workflows/r1.yml\n'
                                            + SIDE)
    for i in range(1, n + 1):
        if i == n:
            files[f'.github/workflows/r{i}.yml'] = LEAF
        else:
            files[f'.github/workflows/r{i}.yml'] = (f'on: workflow_call\njobs:\n  c{i}:\n'
                                                    f'    uses: ./.github/workflows/r{i + 1}.yml\n')
    return files


def unique(n):
    files = {'.github/workflows/many.yml': 'name: many\non: push\njobs:\n' + ''.join(
        f'  u{i:02d}:\n    uses: ./.github/workflows/u{i:02d}.yml\n' for i in range(1, n + 1))
        + '  m:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n' + SIDE}
    for i in range(1, n + 1):
        files[f'.github/workflows/u{i:02d}.yml'] = LEAF
    return files


F['v-call10'] = chain(10)
F['v-call11'] = chain(11)
F['v-call12'] = chain(12)
F['v-call13'] = chain(13)
F['v-call50'] = unique(50)
F['v-call51'] = unique(51)

# --- logs ----------------------------------------------------------------------
F['v-logs'] = {'.github/workflows/logs.yml': (
    'name: logs\non: push\njobs:\n  lines:\n' + OS_MATRIX + '    steps:\n'
    '      - shell: python\n        run: |\n          import sys\n'
    '          sys.stdout.write("".join("line %d\\n" % i for i in range(100000)))\n'
    '          print("DIFF::lines_done=1")\n'
    '      - shell: python\n        run: |\n          print("x" * 65000)\n          print("DIFF::long_done=1")\n'
    '      - shell: python\n        run: |\n          for i in range(3000):\n'
    '              print("::group::g%d" % i); print("in %d" % i); print("::endgroup::")\n'
    '          print("::group::open-never-closed")\n          print("DIFF::groups_done=1")\n'
    '      - shell: python\n        run: |\n          for i in range(200):\n              print("::group::nested%d" % i)\n'
    '          print("DIFF::nested_done=1")\n'
    '      - run: echo "DIFF::job=${{ job.status }}"\n')}

if __name__ == '__main__':
    want = sys.argv[1:] or list(F)
    for k in want:
        write(k, F[k])
        print(k)
