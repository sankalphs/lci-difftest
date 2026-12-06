"""Generate zk fixtures: one workflow file per case (jobs and steps level).

  python findings/zk_gen.py <fixture> [<stem,stem,...>]   all cases (or only the listed stems)
  python findings/zk_gen.py min                          the zk-min-* fixtures

Each case file: `name: <stem>`, `on: push`, then the case jobs. Jobs that could wait for a
runner that does not exist (runs-on cases) get `if: false`: GitHub still parses the file, but
the job never queues. Each file also has job `z` that prints DIFF::ran_<stem>=yes.
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

Z = """  z:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran_{stem}=yes"
"""

U = "runs-on: ubuntu-latest"
S = "steps:\n  - run: echo ok"


def job(jid, body):
    """body: job keys, one per line, at job indentation (4 spaces added)."""
    lines = body.strip('\n').split('\n')
    return f"  {jid}:\n" + ''.join('    ' + ln + '\n' for ln in lines)


def rjob(ro):
    iff = '' if os.environ.get('ZK_NOIF') else "if: false\n"  # ZK_NOIF=1: local lci check only, never push
    return job('a', f"{iff}runs-on: {ro}\n{S}")


def step(st):
    """st: step text after '- ' (later lines at 8 spaces)."""
    return job('a', f"{U}\nsteps:\n  - {st}")


CASES = {
    # runs-on (if: false where a runner may not exist)
    'r01': job('a', f"runs-on: [ubuntu-latest]\n{S}"),
    'r02': rjob("[self-hosted, foo]"),
    'r03': rjob("{group: x}"),
    'r04': rjob("{labels: [ubuntu-latest]}"),
    'r05': rjob("{labels: ubuntu-latest}"),
    'r06': rjob("{group: x, labels: [y]}"),
    'r07': rjob("''"),
    'r08': rjob("[]"),
    'r09': job('a', "runs-on: ${{ 'ubuntu-latest' }}\n" + S),
    'r10': rjob("5"),
    'r11': rjob("foo-unknown"),
    'r12': rjob("{}"),
    'r13': rjob("{labels: []}"),
    'r14': rjob("{group: x, bogus: 1}"),
    'r15': job('a', f"if: false\n{S}"),
    'r16': rjob("[ubuntu-latest, '']"),
    'r17': rjob("~"),
    'r18': job('a', "runs-on: [\"${{ 'ubuntu-latest' }}\"]\n" + S),
    'r19': rjob("[[ubuntu-latest]]"),
    'r20': rjob("{Labels: [x]}"),
    'r21': rjob("{group: ''}"),
    'r22': rjob("{labels: [x], group: [y]}"),
    'r23': rjob("{a: b}"),
    'r24': rjob("true"),
    # needs
    'n01': job('a', f"{U}\n{S}") + job('b', f"needs: a\n{U}\n{S}"),
    'n02': job('a', f"{U}\n{S}") + job('b', f"needs: [a]\n{U}\n{S}"),
    'n03': job('a', f"{U}\n{S}") + job('b', f"needs: nope\n{U}\n{S}"),
    'n04': job('a', f"{U}\n{S}") + job('b', f"needs: [a, a]\n{U}\n{S}"),
    'n05': job('a', f"{U}\n{S}") + job('b', f"needs: []\n{U}\n{S}"),
    'n06': job('a', f"{U}\n{S}") + job('b', f"needs: A\n{U}\n{S}"),
    'n07': job('a', f"{U}\n{S}") + job('b', f"needs: [a, A]\n{U}\n{S}"),
    'n08': job('a', f"{U}\n{S}") + job('b', f"needs: ''\n{U}\n{S}"),
    'n09': job('a', f"{U}\n{S}") + job('b', f"needs: ~\n{U}\n{S}"),
    'n10': job('a', f"{U}\n{S}") + job('b', f"needs: {{a: 1}}\n{U}\n{S}"),
    'n11': job('a', f"{U}\n{S}") + job('b', f"needs: [[a]]\n{U}\n{S}"),
    'n12': job('b', f"needs: b\n{U}\n{S}"),
    'n13': job('Ab', f"{U}\n{S}") + job('b', f"needs: aB\n{U}\n{S}"),
    'n14': job('a', f"{U}\n{S}") + job('b', f"needs: [a, '']\n{U}\n{S}"),
    'n15': job('a', f"{U}\n{S}") + job('b', f"needs: 5\n{U}\n{S}"),
    # job ids
    'i01': job('_job', f"{U}\n{S}"),
    'i02': job('job-x', f"{U}\n{S}") + job('job_x', f"{U}\n{S}"),
    'i03': job("'a b'", f"{U}\n{S}"),
    'i04': job('Build', f"{U}\n{S}") + job('build', f"{U}\n{S}"),
    'i05': job('job-', f"{U}\n{S}"),
    'i06': job('123', f"{U}\n{S}"),
    'i07': job('true', f"{U}\n{S}"),
    'i08': job('~', f"{U}\n{S}"),
    'i09': job('a__-', f"{U}\n{S}"),
    'i10': job('A-1', f"{U}\n{S}"),
    'i11': job('_', f"{U}\n{S}"),
    # steps
    's01': step("uses: actions/checkout@v4\n    run: echo x"),
    's02': step("shell: bash"),
    's03': step("run: echo x\n    with:\n      a: b"),
    's04': step("uses: actions/checkout@v4\n    shell: bash"),
    's05': step("uses: actions/checkout@v4\n    working-directory: ."),
    's06': step("id: 1abc\n    run: echo x"),
    's07': step("id: a-b\n    run: echo x"),
    's08': step("id: a.b\n    run: echo x"),
    's09': job('a', f"{U}\nsteps:\n  - id: x\n    run: echo 1\n  - id: x\n    run: echo 2"),
    's10': job('a', f"{U}\nsteps:\n  - id: X\n    run: echo 1\n  - id: x\n    run: echo 2"),
    's11': step("name: 5\n    run: echo x"),
    's12': step("name: {a: b}\n    run: echo x"),
    's13': step("env: [A=1]\n    run: echo x"),
    's14': step("env: A=1\n    run: echo x"),
    's15': step("if: 5\n    run: echo x"),
    's16': step("if: true\n    run: echo x"),
    's17': step("timeout-minutes: '5'\n    run: echo x"),
    's18': step("timeout-minutes: ${{ 5 }}\n    run: echo x"),
    's19': step("timeout-minutes: -1\n    run: echo x"),
    's20': step("continue-on-error: ${{ true }}\n    run: echo x"),
    's21': step("id: _a\n    run: echo x"),
    's22': step("id: ''\n    run: echo x"),
    's23': step("env: ~\n    run: echo x"),
    's24': step("env:\n      A: {b: 1}\n    run: echo x"),
    's25': step("continue-on-error: 'true'\n    run: echo x"),
    's26': step("uses: ''"),
    's27': step("shell: ''\n    run: echo x"),
    's28': step("working-directory: 5\n    run: echo x"),
    's29': step("if: 1.5\n    run: echo x"),
    's31': step("id: a b\n    run: echo x"),
    's32': step("id: '-a'\n    run: echo x"),
    's33': step("run: [echo x]"),
    's34': step("run: echo x\n    bogus: 1"),
    's35': step("id: 5\n    run: echo x"),
    's36': step("uses: actions/checkout@v4\n    with: [a]"),
    's37': step("uses: actions/checkout@v4\n    with: x"),
    's38': step("continue-on-error: 1\n    run: echo x"),
    's39': step("timeout-minutes: 0\n    run: echo x"),
    's40': step("run: echo x\n    env:\n      A: [1]"),
    # job keys
    'j01': job('a', f"{U}\nsteps: []"),
    'j02': job('a', U),
    'j03': job('a', "uses: ./.github/workflows/called-ok.yml\nsteps:\n  - run: echo x"),
    'j04': job('a', f"{U}\noutputs:\n  o: 5\n{S}"),
    'j05': job('a', f"{U}\noutputs:\n  o: {{a: b}}\n{S}"),
    'j06': job('a', f"{U}\nenv: [A=1]\n{S}"),
    'j07': job('a', f"{U}\ndefaults:\n  run:\n    shell: bogus\n{S}"),
    'j08': job('a', f"{U}\ndefaults:\n  run:\n    foo: 1\n{S}"),
    'j09': job('a', f"{U}\ntimeout-minutes: -1\n{S}"),
    'j10': job('a', f"{U}\nstrategy:\n  fail-fast: false\n{S}"),
    'j11': job('a', f"{U}\nstrategy:\n  matrix: {{}}\n{S}"),
    'j12': job('a', f"{U}\nstrategy:\n  matrix:\n    include: 5\n{S}"),
    'j13': job('a', f"{U}\nstrategy:\n  matrix:\n    include: x\n{S}"),
    'j14': job('a', f"{U}\nstrategy:\n  fail-fast: 'false'\n  matrix:\n    v: [1]\n{S}"),
    'j15': job('a', f"{U}\nstrategy:\n  max-parallel: 0\n  matrix:\n    v: [1]\n{S}"),
    'j16': job('a', f"{U}\ncontainer: ''\n{S}"),
    'j17': job('a', f"{U}\nservices:\n  s: 5\n{S}"),
    'j18': job('a', f"{U}\nconcurrency: ''\n{S}"),
    'j19': job('a', f"name: {{a: b}}\n{U}\n{S}"),
    'j20': job('a', f"{U}\nstrategy: {{}}\n{S}"),
    'j21': job('a', f"{U}\nstrategy:\n  matrix:\n    v: []\n{S}"),
    'j22': job('a', f"{U}\nstrategy:\n  matrix:\n    v: [1]\n    exclude: 5\n{S}"),
    'j23': job('a', f"{U}\nstrategy:\n  max-parallel: -1\n  matrix:\n    v: [1]\n{S}"),
    'j24': job('a', f"{U}\nstrategy:\n  max-parallel: '2'\n  matrix:\n    v: [1]\n{S}"),
    'j25': job('a', f"{U}\ntimeout-minutes: ${{{{ 5 }}}}\n{S}"),
    'j26': job('a', f"{U}\nservices: []\n{S}"),
    'j27': job('a', f"{U}\ncontainer: {{}}\n{S}"),
    'j28': job('a', f"{U}\nconcurrency: {{}}\n{S}"),
    'j29': job('a', f"{U}\noutputs: []\n{S}"),
    'j30': job('a', f"{U}\nenv: A=1\n{S}"),
    'j31': job('a', f"{U}\ndefaults:\n  run:\n    shell: ''\n{S}"),
    'j32': job('a', f"{U}\nstrategy:\n  matrix: x\n{S}"),
    'j33': "  a: ~\n",
    'j34': job('a', f"{U}\nstrategy:\n  matrix:\n    v: 5\n{S}"),
    'j35': job('a', f"{U}\noutputs:\n  o: true\n{S}"),
    'j36': job('a', f"{U}\nstrategy:\n  matrix:\n    include: [5]\n{S}"),
    'j37': job('a', f"{U}\nstrategy:\n  matrix:\n    include: [{{}}]\n{S}"),
    'j38': job('a', f"{U}\ndefaults:\n  shell: bash\n{S}"),
    'j39': job('a', f"{U}\ndefaults: {{}}\n{S}"),
    'j40': job('a', f"{U}\ndefaults:\n  run: {{}}\n{S}"),
    'j41': job('a', f"{U}\nstrategy:\n  fail-fast: 1\n  matrix:\n    v: [1]\n{S}"),
    'j42': job('a', f"{U}\nstrategy:\n  max-parallel: 1.5\n  matrix:\n    v: [1]\n{S}"),
    'j43': job('a', f"{U}\nstrategy:\n  matrix:\n    v: [1]\n    bogus-key: [2]\n  bogus: 1\n{S}"),
    'j44': job('a', f"{U}\nconcurrency:\n  group: ''\n{S}"),
    'j45': job('a', f"{U}\nservices: {{}}\n{S}"),
    'j46': job('a', f"{U}\nenv: ~\n{S}"),
    'j47': job('a', f"{U}\nname: ''\n{S}"),
    'j48': job('a', f"{U}\noutputs:\n  'a b': x\n{S}"),
    'j49': job('a', f"{U}\nstrategy:\n  matrix:\n    v: [1, 1]\n{S}"),
    'j50': job('a', f"{U}\ncontainer: ~\n{S}"),
    'j51': job('a', f"{U}\nbogus: 1\n{S}"),
}

CALLED = """name: called-ok
on: workflow_call
jobs:
  c:
    runs-on: ubuntu-latest
    steps:
      - run: echo called
"""


def write(fx, cases, readme):
    d = os.path.join(ROOT, 'fixtures', fx)
    wd = os.path.join(d, '.github', 'workflows')
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(wd)
    for k, body in sorted(cases.items()):
        with open(os.path.join(wd, k + '.yml'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(body)
    with open(os.path.join(wd, 'called-ok.yml'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(CALLED)
    with open(os.path.join(d, 'README.md'), 'w', newline='\n') as f:
        f.write(readme)


def case_file(stem, jobs):
    return f"name: {stem}\non: push\njobs:\n" + jobs + Z.format(stem=stem)


MIN_JOB = """  ok:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - run: echo "DIFF::ran_{stem}=yes"
        shell: bash
  red:
    runs-on: ubuntu-latest
    steps:
      - run: exit 3
"""

MX = "strategy:\n  matrix:\n    os: [ubuntu-latest, windows-latest]\nruns-on: ${{ matrix.os }}"
MS = "steps:\n  - run: echo \"DIFF::a_${{ matrix.os }}=yes\"\n    shell: bash"

# fixture -> {stem: case jobs text}; the ok matrix job and the red job are added to every file
MIN = {
    # lci refuses, GitHub accepts
    'zk-min-shellbogus': {'b1': job('a', f"{MX}\ndefaults:\n  run:\n    shell: bogus\n{S}")},
    'zk-min-shellperl': {'b2': job('a', MX + "\nsteps:\n  - shell: perl\n    run: print \"DIFF::perl_${{ matrix.os }}=yes\\n\";")},
    'zk-min-maxpar': {'m1': job('a', f"{U}\nstrategy:\n  max-parallel: 0\n  matrix:\n    v: [1, 2]\n{S}"),
                      'm2': job('a', f"{U}\nstrategy:\n  max-parallel: -1\n  matrix:\n    v: [1, 2]\n{S}"),
                      'm3': job('a', f"{U}\nstrategy:\n  max-parallel: 1.5\n  matrix:\n    v: [1, 2]\n{S}")},
    'zk-min-svcscalar': {'v1': job('a', f"{U}\nservices:\n  s: 5\n{S}")},
    'zk-min-svcimage': {'w1': job('a', f"{U}\nservices:\n  s: redis:7\n" + "steps:\n  - run: echo \"DIFF::svc=yes\"")},
    'zk-min-usesempty': {'u1': job('a', f"{U}\nsteps:\n  - uses: ''")},
    # lci accepts, GitHub refuses
    'zk-min-concurrency': {'c1': job('a', f"{MX}\nconcurrency: ''\n{MS}"),
                           'c2': job('a', f"{MX}\nconcurrency: {{}}\n{MS}"),
                           'c3': job('a', f"{MX}\nconcurrency:\n  group: ''\n{MS}")},
    'zk-min-emptyval': {'e1': job('a', f"{MX}\ndefaults:\n  run:\n    shell: ''\n{MS}"),
                        'e2': job('a', MX + "\nsteps:\n  - shell: ''\n    run: echo \"DIFF::a_${{ matrix.os }}=yes\""),
                        'e3': job('a', MX + "\nsteps:\n  - id: ''\n    run: echo \"DIFF::a_${{ matrix.os }}=yes\"\n    shell: bash"),
                        'e4': job('a', MX + "\nsteps:\n  - uses: ''\n  - run: echo \"DIFF::a_${{ matrix.os }}=yes\"\n    shell: bash")},
    'zk-min-containerempty': {'k1': job('a', f"{U}\ncontainer: {{}}\n{S}")},
    'zk-min-includeempty': {'x1': job('a', "strategy:\n  matrix:\n    os: [ubuntu-latest, windows-latest]\n"
                                           "    include: [{}]\nruns-on: ${{ matrix.os }}\n" + MS)},
    'zk-min-runsonempty': {'o1': rjob("''"), 'o2': rjob("[ubuntu-latest, '']"), 'o3': rjob("~"), 'o4': rjob("{group: ''}")},
}


def min_file(stem, jobs):
    return f"name: {stem}\non: push\njobs:\n" + jobs + MIN_JOB.format(stem=stem)


def main():
    if sys.argv[1] == 'min':
        for fx, files in MIN.items():
            if len(sys.argv) > 2 and fx not in sys.argv[2].split(','):
                continue
            write(fx, {k: min_file(k, v) for k, v in files.items()}, f"zk minimal fixture {fx}.\n")
        return
    fx = sys.argv[1]
    only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
    cases = {k: case_file(k, v) for k, v in CASES.items() if not only or k in only}
    write(fx, cases, f"zk fixture {fx}: one workflow per case (jobs/steps level).\n")


if __name__ == '__main__':
    main()
