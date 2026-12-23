"""Cases of findings/pj_tool.py."""
CASES = {}


def case(name, what, base, mut=None, **kw):
    CASES[name] = dict(what=what, base=base, mut=mut, **kw)


W = '.github/workflows/ci.yml'
HEAD = 'on: push\n'


def one(steps, extra='', jobx=''):
    return HEAD + extra + 'jobs:\n  t:\n    runs-on: ubuntu-latest\n' + jobx + '    steps:\n      - uses: actions/checkout@v4\n' + steps


def tc(job='ci.yml/t', inputs='["src/**"]', more=''):
    return f'task_cache:\n  - job: {job}\n    inputs: {inputs}\n{more}'


OK, BAD = 'echo check ok\n', 'echo planted; exit 7\n'


def script(name, what, steps, path='ci/check.sh', extra='', jobx='', files=None):
    case(name, 'task_cache script name: ' + what, {W: one(steps, extra, jobx), '.lci.yml': tc(), 'src/a.txt': 'a\n', path: OK, **(files or {})}, {path: BAD})


script('s-plain', 'control, plain word', '      - run: bash ci/check.sh\n')
script('s-envctx', 'bash ${{ env.SCRIPT }}', '      - run: bash ${{ env.SCRIPT }}\n', extra='env:\n  SCRIPT: ci/check.sh\n')
script('s-envargs', '$CMD with env CMD: bash ci/check.sh', '      - run: $CMD\n', extra='env:\n  CMD: bash ci/check.sh\n')
script('s-pwd', 'bash "$PWD/ci/check.sh"', '      - run: bash "$PWD/ci/check.sh"\n')
script('s-pwdsub', 'bash $(pwd)/ci/check.sh', '      - run: bash $(pwd)/ci/check.sh\n')
script('s-default', 'bash "${SCRIPT:-ci/check.sh}"', '      - run: bash "${SCRIPT:-ci/check.sh}"\n')
script('s-nummat', 'ci/check-${{ matrix.shard }}.sh with a number matrix', '      - run: bash ci/check-${{ matrix.shard }}.sh\n', path='ci/check-1.sh',
       jobx='    strategy:\n      matrix:\n        shard: [1]\n')
script('s-strmat', 'control: string matrix', '      - run: bash ci/check-${{ matrix.shard }}.sh\n', path='ci/check-a.sh',
       jobx='    strategy:\n      matrix:\n        shard: [a]\n')
script('s-envmat', 'job env SCRIPT: ci/${{ matrix.x }}.sh, $SCRIPT', '      - run: bash "$SCRIPT"\n', path='ci/check-a.sh',
       jobx='    strategy:\n      matrix:\n        x: [a]\n    env:\n      SCRIPT: ci/check-${{ matrix.x }}.sh\n')
script('s-vars', 'vars.SCRIPT', '      - run: bash ${{ vars.SCRIPT }}\n')
CASES['s-vars']['base']['.lci.yml'] += 'vars:\n  SCRIPT: ci/check.sh\n'
script('s-shvar', 'S=ci; bash $S/check.sh', '      - run: |\n          D=ci\n          bash $D/check.sh\n')
script('s-glob', 'for f in ci/*.sh', '      - run: for f in ci/*.sh; do bash $f || exit 1; done\n')
script('s-bracem', '-fci/check.mk', '      - run: make -fci/check.mk\n', path='ci/check.mk')
CASES['s-bracem']['base']['ci/check.mk'] = 'all:\n\techo ok\n'
CASES['s-bracem']['mut'] = {'ci/check.mk': 'all:\n\texit 7\n'}
script('s-with', 'control: defaults.run.working-directory', '      - run: bash check.sh\n', extra='defaults:\n  run:\n    working-directory: ci\n')
script('s-par', 'script in a parallel: group', '      - parallel:\n          - run: bash ci/check.sh\n          - run: echo b\n')
script('s-bg', 'script in a background step', '      - id: b\n        run: bash ci/check.sh\n        background: true\n      - wait: b\n')
script('s-jobsha', 'job.workflow_sha', '      - run: echo "${{ job.workflow_sha }}" | cut -c1-4\n')

NODE = '      - uses: actions/setup-node@v4\n        with:\n          node-version: 22\n'
PKG = {'package.json': '{"name": "x", "version": "1.0.0", "private": true}\n',
       'package-lock.json': '{"name": "x", "version": "1.0.0", "lockfileVersion": 3, "requires": true, "packages": {"": {"name": "x", "version": "1.0.0"}}}\n'}
case('l-npm', 'setup-node cache: npm, default lock file deleted',
     {W: one(NODE + '          cache: npm\n      - run: echo lint ok\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n', **PKG}, {'package-lock.json': None})
case('l-pip', 'setup-python cache: pip, requirements.txt deleted',
     {W: one("      - uses: actions/setup-python@v5\n        with:\n          python-version: '3.12'\n          cache: pip\n      - run: echo lint ok\n"), '.lci.yml': tc(), 'src/a.txt': 'a\n', 'requirements.txt': '\n'}, {'requirements.txt': None})
case('l-maven', 'setup-java cache: maven, pom.xml deleted',
     {W: one("      - uses: actions/setup-java@v4\n        with:\n          distribution: temurin\n          java-version: 21\n          cache: maven\n      - run: echo lint ok\n"), '.lci.yml': tc(), 'src/a.txt': 'a\n', 'pom.xml': '<project/>\n'}, {'pom.xml': None})
case('l-pipinst', 'setup-python pip-install: -r requirements.txt changed to a package that does not exist',
     {W: one("      - uses: actions/setup-python@v6\n        with:\n          python-version: '3.12'\n          pip-install: -r requirements.txt\n      - run: echo lint ok\n"), '.lci.yml': tc(), 'src/a.txt': 'a\n', 'requirements.txt': 'iniconfig==2.0.0\n'}, {'requirements.txt': 'iniconfig==99.0.0\n'})

SW = HEAD + '''jobs:
  t:
    name: test ${{ matrix.os }}
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        os: [linux]
        db: [good, bad]
    steps:
      - run: test ${{ matrix.db }} = good
'''
case('f-samename', '--failed: two legs with one name', {W: SW}, None, a2=['--failed'])
# the same with exact versions and toolchains: local, so the task cache is on
for _n, _a, _b in (('l-npm', 'node-version: 22\n', 'node-version: 22.12.0\n'), ('l-pip', "'3.12'", "'3.12.3'"), ('l-maven', '21\n', '21\n'), ('l-pipinst', "'3.12'", "'3.12.3'")):
    _c = CASES[_n]
    CASES[_n + '-loc'] = dict(_c, base=dict(_c['base'], **{'.lci.yml': tc(more='toolchains: local\n')}))

UP = '''      - run: echo "$GITHUB_RUN_ATTEMPT" > att.txt
      - uses: actions/upload-artifact@v4
        with:
          name: att
          path: att.txt
'''
DOWN = '''      - uses: actions/download-artifact@v4
        with:
          name: att
          path: dl
      - run: test "$(cat dl/att.txt)" = 1
'''
case('g-skip', '--rerun: a needs b(skipped) needs c(uploads the attempt); a if: always()', {W: HEAD + '''jobs:
  c:
    runs-on: ubuntu-latest
    steps:
''' + UP + '''  b:
    needs: c
    if: ${{ false }}
    runs-on: ubuntu-latest
    steps:
      - run: echo b
  a:
    needs: b
    if: always()
    runs-on: ubuntu-latest
    steps:
''' + DOWN, '.gitignore': 'att.txt\ndl/\n'}, a2=['--rerun', 'last'])
case('g-direct', 'control: a needs c', {W: CASES['g-skip']['base'][W].replace('needs: b', 'needs: c'), '.gitignore': 'att.txt\ndl/\n'}, a2=['--rerun', 'last'])
case('g-pass', '--rerun: a needs b(cached pass) needs c(uploads the attempt)', {W: CASES['g-skip']['base'][W].replace('    if: ${{ false }}\n', ''), '.gitignore': 'att.txt\ndl/\n'}, a2=['--rerun', 'last'])
case('g-call', '--rerun: a needs a call whose job uploads the attempt', {W: HEAD + '''jobs:
  c:
    uses: ./.github/workflows/up.yml
  a:
    needs: c
    runs-on: ubuntu-latest
    steps:
''' + DOWN, '.github/workflows/up.yml': 'on: workflow_call\njobs:\n  u:\n    runs-on: ubuntu-latest\n    steps:\n' + UP, '.gitignore': 'att.txt\ndl/\n'}, a2=['--rerun', 'last'])
case('g-callskip', '--rerun: the call needs a skipped job of a job that uploads the attempt', {W: HEAD + '''jobs:
  c:
    runs-on: ubuntu-latest
    steps:
''' + UP + '''  a:
    needs: c
    uses: ./.github/workflows/down.yml
''', '.github/workflows/down.yml': 'on: workflow_call\njobs:\n  d:\n    runs-on: ubuntu-latest\n    steps:\n' + DOWN, '.gitignore': 'att.txt\ndl/\n'}, a2=['--rerun', 'last'])
case('g-par', '--rerun: attempt read in a parallel group', {W: HEAD + '''jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - id: x
            run: test ${{ github.run_attempt }} = 1
          - id: y
            run: echo y
'''}, a2=['--rerun', 'last'])
case('g-shim', '--rerun: attempt read by a shim with:', {W: HEAD + '''jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          path: a${{ github.run_attempt }}
      - run: test -d a1
''', '.gitignore': 'a1/\na2/\n'}, a2=['--rerun', 'last'])

MX = HEAD + '''jobs:
  mx:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        k: [a, b]
    steps:
      - run: echo "${{ matrix.k }} $GITHUB_RUN_ATTEMPT" > out.txt
      - uses: actions/upload-artifact@v4
        with:
          name: out-${{ matrix.k }}
          path: out.txt
      - run: test ${{ matrix.k }}$GITHUB_RUN_ATTEMPT != b1
  use:
    needs: mx
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with:
          path: dl
      - run: echo "DIFF::a=$(cat dl/out-a/out.txt)"; echo "DIFF::b=$(cat dl/out-b/out.txt)"
'''
case('f-upload', '--failed: a leg uploads, fails, and uploads the same name on attempt 2', {W: MX, '.gitignore': 'out.txt\ndl/\n'}, a2=['--rerun', 'last', '--failed'], a3=['--rerun', 'last', '--failed'])
case('f-samename3', '--rerun last --failed: two legs with one name', {W: SW}, None, a2=['--rerun', 'last', '--failed'])
case('f-samecall', '--failed: two call legs with one name', {W: HEAD + '''jobs:
  c:
    name: deploy
    strategy:
      fail-fast: false
      matrix:
        db: [good, bad]
    uses: ./.github/workflows/w.yml
    with:
      db: ${{ matrix.db }}
''', '.github/workflows/w.yml': '''on:
  workflow_call:
    inputs:
      db:
        type: string
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - run: test ${{ inputs.db }} = good
'''}, a2=['--failed'])
JS = HEAD + '''jobs:
  rev:
    runs-on: ubuntu-latest
    outputs:
      sha: ${{ job.workflow_sha }}
    steps:
      - uses: actions/checkout@v4
      - run: echo rev
  chk:
    needs: rev
    runs-on: ubuntu-latest
    steps:
      - run: test "${{ needs.rev.outputs.sha }}" = "$GITHUB_SHA"
'''
case('t-jobsha', 'task_cache: outputs from job.workflow_sha', {W: JS, '.lci.yml': tc('ci.yml/rev'), 'src/a.txt': 'a\n'}, {'README': 'x\n'})
case('t-gitmod', 'task_cache: checkout submodules: true, .gitmodules broken', {W: one('          \n').replace('checkout@v4\n', 'checkout@v4\n        with:\n          submodules: true\n      - run: echo ok\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n', '.gitmodules': '# none\n'}, {'.gitmodules': '[submodule "x"\n'})
case('t-removed', 'task_cache: file named only by a test -f (control)', {W: one('      - run: test ! -f BROKEN\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n'}, {'BROKEN': 'x\n'})

script('s-exprmat', 'matrix from fromJSON', '      - run: bash ci/check-${{ matrix.x }}.sh\n', path='ci/check-a.sh',
       jobx='    strategy:\n      matrix:\n        x: ${{ fromJSON(\'["a"]\') }}\n')
script('s-objmat', 'object matrix value: ${{ matrix.t.script }}', '      - run: bash ${{ matrix.t.script }}\n',
       jobx='    strategy:\n      matrix:\n        t:\n          - {name: a, script: ci/check.sh}\n')
script('s-incl', 'control: include only', '      - run: bash ${{ matrix.script }}\n',
       jobx='    strategy:\n      matrix:\n        include:\n          - {name: a, script: ci/check.sh}\n')
script('s-incl2', 'include-only matrix with the script in another case', '      - run: bash ${{ matrix.Script }}\n',
       jobx='    strategy:\n      matrix:\n        include:\n          - {name: a, script: ci/check.sh}\n')
script('s-matidx', "matrix['script']", "      - run: bash ${{ matrix['script'] }}\n",
       jobx='    strategy:\n      matrix:\n        script: [ci/check.sh]\n')
script('s-mix', 'string matrix and an unrelated number expression in the step', '      - run: bash ci/check-${{ matrix.x }}.sh ${{ matrix.n }}\n', path='ci/check-a.sh',
       jobx='    strategy:\n      matrix:\n        x: [a]\n        n: [1]\n')
script('s-os', 'ci/check-${{ runner.os }}.sh', '      - run: bash ci/check-${{ runner.os }}.sh\n', path='ci/check-Linux.sh')
script('s-osenv', 'ci/check-$RUNNER_OS.sh', '      - run: bash ci/check-$RUNNER_OS.sh\n', path='ci/check-Linux.sh')
script('s-out', 'path from a step output', '      - id: p\n        run: echo "f=ci/check.sh" >> "$GITHUB_OUTPUT"\n      - run: bash ${{ steps.p.outputs.f }}\n')
script('s-cont', 'control: line continuation', '      - run: |\n          bash \\\n            ci/check.sh\n')
script('s-shellenv', 'shell: bash ${{ env.W }} {0}', '      - run: echo hi\n        shell: bash ci/wrap.sh {0}\n', path='ci/wrap.sh')
CASES['s-shellenv']['base']['ci/wrap.sh'] = 'bash "$1"\n'
case('t-envcmd', 'task_cache: a git command in an env value', {W: one('      - run: "! $SUBJECT | grep -qi mutation"\n', 'env:\n  SUBJECT: git log -1 --format=%s\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n'}, {'README': 'x\n'})
case('t-exprcmd', 'task_cache: a git command through ${{ env }}', {W: one('      - run: "! ${{ env.SUBJECT }} | grep -qi mutation"\n', 'env:\n  SUBJECT: git log -1 --format=%s\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n'}, {'README': 'x\n'})

UB = HEAD + '''jobs:
  up:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi > out.txt
      - id: u
        uses: actions/upload-artifact@v4
        background: true
        with:
          name: o
          path: out.txt
      - run: sleep 2
END  use:
    needs: up
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: o
          path: dl
      - run: cat dl/out.txt; echo ${{ github.run_id }}
'''
for _n, _t in (('wait', '      - wait: u\n'), ('none', ''), ('cancel', '      - cancel: u\n'), ('all', '      - wait-all: true\n')):
    case('b-up-' + _n, 'background upload, then ' + _n + '; run again', {W: UB.replace('END', _t), '.gitignore': 'out.txt\ndl/\n'})

NC = HEAD + '''jobs:
  c:
    name: deploy ${{ matrix.env }}
    strategy:
      fail-fast: false
      matrix:
        env: [prod]
        db: [good, bad]
    uses: ./.github/workflows/w.yml
    with:
      db: ${{ matrix.db }}
'''
case('f-samecall2', '--failed: two call legs with one name', {W: NC, '.github/workflows/w.yml': CASES['f-samecall']['base']['.github/workflows/w.yml']}, a2=['--failed'])

# realistic repos with correct declarations: each mutation must miss
PY = {W: one('''      - run: python3 -m pytest -q
'''), '.lci.yml': tc(inputs='["pkg/**", "tests/**", "data/**", pyproject.toml, conftest.py]'), 'pkg/__init__.py': '', 'pkg/calc.py': 'import json, pathlib\nROOT = pathlib.Path(__file__).parent.parent\n\n\ndef rates():\n    return json.loads((ROOT / "data" / "rates.json").read_text())\n',
      'data/rates.json': '{"eur": 1.1}\n', 'tests/test_calc.py': 'from pkg.calc import rates\n\n\ndef test_r(limit):\n    assert rates()["eur"] < limit\n', 'conftest.py': 'import pytest\n\n\n@pytest.fixture\ndef limit():\n    return 2\n',
      'pyproject.toml': '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n', '.gitignore': '__pycache__/\n.pytest_cache/\n'}
case('r-py-data', 'pytest reads data/rates.json', PY, {'data/rates.json': '{"eur": 9}\n'})
case('r-py-conf', 'conftest fixture', PY, {'conftest.py': PY['conftest.py'].replace('return 2', 'return 1')})
case('r-py-cfg', 'pyproject filterwarnings/testpaths', PY, {'pyproject.toml': '[tool.pytest.ini_options]\ntestpaths = ["tests"]\naddopts = "--no-such-flag"\n'})
GO = {W: one('      - run: go generate ./... && go test -tags itest ./...\n'), '.lci.yml': tc(inputs='[go.mod, "**/*.go", "**/testdata/**", "**/*.tmpl"]'), 'go.mod': 'module ex.test/m\n\ngo 1.22\n',
      'a/a.go': 'package a\n\nimport _ "embed"\n\n//go:generate cp in.tmpl gen.txt\n\n//go:embed in.tmpl\nvar T string\n', 'a/in.tmpl': 'hello\n', 'a/testdata/want.txt': 'hello\n', '.gitignore': 'gen.txt\n',
      'a/a_test.go': '//go:build itest\n\npackage a\n\nimport (\n\t"os"\n\t"testing"\n)\n\nfunc TestT(t *testing.T) {\n\tw, _ := os.ReadFile("testdata/want.txt")\n\tif string(w) != T {\n\t\tt.Fatal(T)\n\t}\n}\n'}
case('r-go-embed', 'go:embed file', GO, {'a/in.tmpl': 'bye\n'})
case('r-go-td', 'testdata', GO, {'a/testdata/want.txt': 'bye\n'})
case('r-go-link', 'testdata through a symlinked file', dict(GO, **{'a/testdata/want.txt': ('link', '../../golden.txt'), 'golden.txt': 'hello\n'}), {'golden.txt': 'bye\n'})
COMP = {W: HEAD + '''jobs:
  gen:
    runs-on: ubuntu-latest
    outputs:
      n: ${{ steps.g.outputs.n }}
    steps:
      - uses: actions/checkout@v4
      - id: g
        uses: ./.github/actions/gen
  use:
    needs: gen
    runs-on: ubuntu-latest
    steps:
      - run: test "${{ needs.gen.outputs.n }}" = 1
''', '.github/actions/gen/action.yml': 'name: gen\noutputs:\n  n:\n    value: ${{ steps.x.outputs.n }}\nruns:\n  using: composite\n  steps:\n    - id: x\n      shell: bash\n      run: bash "$GITHUB_ACTION_PATH/gen.sh"\n', '.github/actions/gen/gen.sh': 'echo n=1 >> "$GITHUB_OUTPUT"\n'}
case('r-comp', 'composite script edit', COMP, {'.github/actions/gen/gen.sh': 'echo n=2 >> "$GITHUB_OUTPUT"\n'})

case('f-static', '--failed: a static job name', {W: SW.replace('test ${{ matrix.os }}\n', 'unit tests\n')}, a2=['--failed'])
RA = HEAD + '''jobs:
  id1:
    runs-on: ubuntu-latest
    steps:
      - if: github.run_attempt == '1'
        run: echo one > one.txt
      - if: github.run_attempt == '1'
        uses: actions/upload-artifact@v4
        with:
          name: one
          path: one.txt
  use:
    needs: id1
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: one
          path: dl
      - run: echo "DIFF::one=$(cat dl/one.txt)"
'''
case('g-rerunart', '--rerun: artifact of attempt 1 only', {W: RA, '.gitignore': 'one.txt\ndl/\n'}, a2=['--rerun', 'last'])

# ---- published fixtures (pj_tool.py export <case> <fixture> writes the mutated tree) ----
FN = HEAD + '''jobs:
  t:
    name: test ${{ matrix.os }}
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest]
        db: [sqlite, postgres]
    steps:
      - run: echo "DIFF::${{ matrix.db }}=attempt$GITHUB_RUN_ATTEMPT"
      - run: test ${{ matrix.db }} = sqlite   # planted: the postgres leg fails
'''
case('min-failname', '--failed: legs with one name', {W: FN, '.github/workflows/call.yml': NC.replace('[good, bad]', '[sqlite, postgres]'),
     '.github/workflows/w.yml': CASES['f-samecall']['base']['.github/workflows/w.yml'].replace('= good', '= sqlite')}, {}, a2=['--failed'])

JOBS = {  # job id -> (script file, job lines before steps, run line)
    'plain': ('ci/plain.sh', '', 'bash ci/plain.sh'),
    'envexpr': ('ci/envexpr.sh', '    env: {SCRIPT: ci/envexpr.sh}\n', 'bash ${{ env.SCRIPT }}'),
    'envargs': ('ci/envargs.sh', '    env: {TEST_CMD: bash ci/envargs.sh}\n', '$TEST_CMD'),
    'envdefault': ('ci/envdefault.sh', '', 'bash "${SCRIPT:-ci/envdefault.sh}"'),
    'pwd': ('ci/pwd.sh', '', 'bash "$PWD/ci/pwd.sh"'),
    'shard': ('ci/shard-1.sh', '    strategy: {matrix: {shard: [1]}}\n', 'bash ci/shard-${{ matrix.shard }}.sh'),
    'object': ('ci/object.sh', '    strategy: {matrix: {t: [{name: a, script: ci/object.sh}]}}\n', 'bash ${{ matrix.t.script }}'),
    'dynmatrix': ('ci/dyn-a.sh', '    strategy: {matrix: {x: "${{ fromJSON(\'[\\"a\\"]\') }}"}}\n', 'bash ci/dyn-${{ matrix.x }}.sh'),
    'index': ('ci/index.sh', '    strategy: {matrix: {script: [ci/index.sh]}}\n', "bash ${{ matrix['script'] }}"),
    'flag': ('ci/flag.mk', '', 'make -s -fci/flag.mk'),
    'runneros': ('ci/os-Linux.sh', '', 'bash ci/os-${{ runner.os }}.sh'),
}
_wf = HEAD + 'jobs:\n'
_b, _m, _y = {'src/a.txt': 'a\n'}, {}, 'task_cache:\n'
for _j, (_f, _x, _r) in JOBS.items():
    _wf += f'  {_j}:\n    runs-on: ubuntu-latest\n{_x}    steps:\n      - uses: actions/checkout@v4\n      - run: {_r}\n'
    _b[_f], _m[_f] = f'echo "DIFF::{_j}=v1"\n', f'echo "DIFF::{_j}=v2"; exit 3\n'
    _y += f'  - {{job: ci.yml/{_j}, inputs: ["src/**"]}}\n'
_b['ci/flag.mk'], _m['ci/flag.mk'] = 'all:\n\t@echo "DIFF::flag=v1"\n', 'all:\n\t@echo "DIFF::flag=v2"; exit 3\n'
_wf += '''  gitcmd:
    runs-on: ubuntu-latest
    env: {SUBJECT_CMD: git log -1 --format=%s}
    steps:
      - uses: actions/checkout@v4
      - run: |
          s=$($SUBJECT_CMD)
          echo "DIFF::subject=$s"
          case "$s" in fixture*|mutation*) exit 4;; esac   # planted: this commit message is refused
'''
_y += '  - {job: ci.yml/gitcmd, inputs: ["src/**"]}\n'
case('min-tcname', 'task_cache: script names', dict(_b, **{W: _wf, '.lci.yml': _y}), _m)

SETUP = '''  npm:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: {node-version: 22, cache: npm}
      - run: echo "DIFF::npm=ran"
  pip:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: '3.12', cache: pip}
      - run: echo "DIFF::pip=ran"
  maven:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: {distribution: temurin, java-version: 21, cache: maven}
      - run: echo "DIFF::maven=ran"
  pipinst:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v6
        with: {python-version: '3.12', pip-install: -r ci/tools.txt}
      - run: echo "DIFF::pipinst=ran"
  npmauto:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v5
        with: {node-version: 22}
      - run: echo "DIFF::npmauto=ran"
'''
case('min-tcsetup', 'task_cache: files that a setup-* step reads', {W: HEAD + 'jobs:\n' + SETUP, 'src/a.txt': 'a\n', 'requirements.txt': 'iniconfig==2.0.0\n', 'pom.xml': '<project/>\n', 'ci/tools.txt': 'iniconfig==2.0.0\n', **PKG,
     '.lci.yml': 'toolchains: local\ntask_cache:\n' + ''.join(f'  - {{job: ci.yml/{j}, inputs: ["src/**"]}}\n' for j in ('npm', 'pip', 'maven', 'pipinst', 'npmauto'))},
     {'package.json': PKG['package.json'].replace('"private"', '"packageManager": "npm@10.9.0", "private"'), 'package-lock.json': None, 'requirements.txt': None, 'pom.xml': None, 'ci/tools.txt': 'iniconfig==99.0.0\n'})
case('min-tcsub', 'task_cache: checkout submodules: true and .gitmodules', {W: HEAD + '''jobs:
  sub:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          submodules: true
      - run: echo "DIFF::sub=ran"
''', 'src/a.txt': 'a\n', '.gitmodules': '# no submodules yet\n', '.lci.yml': tc('ci.yml/sub')}, {'.gitmodules': '[submodule "lib"\n\tpath = lib\n'})
case('min-tcjobsha', 'task_cache: job.workflow_sha', {W: JS.replace('echo rev', 'echo "DIFF::rev=ran"'), 'src/a.txt': 'a\n', '.lci.yml': tc('ci.yml/rev')}, {'NOTES': 'x\n'})
case('min-rerunart', '--rerun: artifact of attempt 1', {W: RA, '.gitignore': 'one.txt\ndl/\n'}, {}, a2=['--rerun', 'last'])
case('failed-art', '--failed: artifacts of both attempts', {W: MX.replace('test ${{ matrix.k }}$GITHUB', 'echo "DIFF::leg_${{ matrix.k }}=$GITHUB_RUN_ATTEMPT"; test ${{ matrix.k }}$GITHUB'), '.gitignore': 'out.txt\ndl/\n'}, {}, a2=['--rerun', 'last', '--failed'])

import json as _j2
WS = {W: one('''      - run: npm ci
      - run: npm test
'''), 'package.json': '{"name":"root","version":"1.0.0","private":true,"workspaces":["packages/*"],"scripts":{"test":"mycli"}}\n',
      'packages/cli/package.json': '{"name":"cli","version":"1.0.0","bin":{"mycli":"./cli.js"}}\n', 'packages/cli/cli.js': '#!/usr/bin/env node\nconsole.log("DIFF::cli=ok")\n',
      'package-lock.json': _j2.dumps({"name": "root", "version": "1.0.0", "lockfileVersion": 3, "requires": True, "packages": {
          "": {"name": "root", "version": "1.0.0", "workspaces": ["packages/*"]}, "node_modules/cli": {"resolved": "packages/cli", "link": True},
          "packages/cli": {"version": "1.0.0", "bin": {"mycli": "cli.js"}}}}, indent=2) + '\n', '.gitignore': 'node_modules/\n', '.lci.yml': 'reuse: [npm-ci]\n'}
case('n-bin-iso', 'npm-ci reuse --isolate: workspace bin stored as 100644', WS, {'README': 'x\n'}, args=['--isolate'])
case('n-bin-sh', 'npm-ci reuse shared: workspace bin stored as 100644, git checkout between', WS, lambda d, e: (git_(d, e, 'checkout', '-q', '.'), git_(d, e, 'commit', '-q', '--allow-empty', '-m', 'm')), commit=False)
case('n-bin-snap', 'npm-ci-snapshot --isolate: workspace bin stored as 100644', dict(WS, **{'.lci.yml': 'reuse: [npm-ci-snapshot]\n'}), {'README': 'x\n'}, args=['--isolate'])


def git_(d, e, *a):
    import subprocess
    subprocess.run(['git', '-C', d] + list(a), env=e, check=True)
    # git checkout alone keeps the mode when only the mode differs from the index on some hosts: force the index mode
    import os
    if a[0] == 'checkout':
        os.chmod(os.path.join(d, 'packages/cli/cli.js'), 0o644)

GAP = {W: HEAD + """jobs:
  ref:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {ref: old}
      - run: echo ok
  mism:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-node@v4
        with: {node-version: 20}
      - run: echo ok
  rem:
    runs-on: ubuntu-latest
    steps:
      - uses: some/action@v1
      - run: echo ok
  box:
    runs-on: ubuntu-latest
    container: alpine:3
    steps:
      - run: echo ok
  oidc:
    runs-on: ubuntu-latest
    permissions: {id-token: write}
    steps:
      - run: echo ok
  sum:
    runs-on: ubuntu-latest
    steps:
      - run: echo "::warning::w1"; echo hi >> $GITHUB_STEP_SUMMARY
""", '.lci.yml': 'toolchains: local\n', 'src/a.txt': 'a\n'}
case('p-gaps', 'gaps and parity of a hit', GAP, lambda d, e: git_(d, e, 'branch', 'x'), commit=False)

# ---- the kept slot of an isolated leg (ADR 0079, 0122): the slot must equal a fresh checkout ----


def slot(name, what, run, base, mut, **kw):
    case(name, '--isolate slot: ' + what, {W: one('      - run: |\n' + ''.join('          ' + l + '\n' for l in run)), **base}, mut, args=['--isolate'], **kw)


SHOW = ['git status --porcelain', 'ls -lR --time-style=+ . | grep -v total | sha1sum']
slot('i-eol', '.gitattributes eol=crlf added', ['! grep -q $(printf "\\r") a.txt'], {'a.txt': 'x\ny\n'}, {'.gitattributes': '*.txt text eol=crlf\n'})
slot('i-eol2', '.gitattributes eol=crlf removed', ['grep -q $(printf "\\r") a.txt'], {'a.txt': 'x\ny\n', '.gitattributes': '*.txt text eol=crlf\n'}, {'.gitattributes': '# none\n'})
slot('i-enc', 'working-tree-encoding added', ['grep -q x a.txt; test "$(wc -c < a.txt)" = 4'], {'a.txt': 'x\ny\n'}, {'.gitattributes': 'a.txt text working-tree-encoding=UTF-16LE\n'})
slot('i-ident', 'ident added', ['grep -q "[$]Id[$]" a.txt'], {'a.txt': '$Id$\n'}, {'.gitattributes': 'a.txt ident\n'})
slot('i-sub', '.gitattributes in a subfolder', ['! grep -q $(printf "\\r") d/a.txt'], {'d/a.txt': 'x\ny\n'}, {'d/.gitattributes': '*.txt text eol=crlf\n'})
slot('i-dirlink', 'a folder becomes a symlink', ['test ! -L d; cat d/a.txt; test ! -L d'], {'d/a.txt': 'x\n', 'e/a.txt': 'y\n'}, {'d': ('link', 'e')})
slot('i-linkdir', 'a symlink becomes a folder', ['test -L d'], {'d': ('link', 'e'), 'e/a.txt': 'y\n'}, {'d': None, 'd/a.txt': 'z\n'})
slot('i-touch', 'a step edits a tracked file, same size and time', ['touch -r a.txt /tmp/pjref; grep -q good a.txt; echo badd > a.txt; touch -r /tmp/pjref a.txt'], {'a.txt': 'good\n'}, {'README': 'x\n'})
slot('i-mode', 'a step runs chmod on a tracked file and an ignored one', ['test "$(stat -c %a a.sh)" = 644; chmod 777 a.sh; mkdir -p out; test ! -e out/x; touch out/x'], {'a.sh': 'x\n', '.gitignore': 'out/\n'}, {'README': 'x\n'})
slot('i-empty', 'an empty folder stays', ['test ! -d emp; mkdir emp; mkdir -p deep/er'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-gitcfg', 'a step sets local git config, hooks, exclude, a branch, a tag, a stash, a ref', ['test -z "$(git config --local user.name)"; test ! -e .git/hooks/pre-commit; git config --local user.name z; touch .git/hooks/pre-commit; ! grep -q zz .git/info/exclude; echo zz >> .git/info/exclude; test -z "$(git tag)"; git tag t1; test -z "$(git branch --list b1)"; git branch b1; test ! -e .git/zz; touch .git/zz; test -z "$(git for-each-ref refs/zz)"; git update-ref refs/zz/a HEAD; test ! -e .git/info/attributes; echo "* text" > .git/info/attributes; test ! -e .git/refs/stash; echo q > a.sh; git -c user.name=a -c user.email=b stash'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-parent', 'files beside the workspace and in RUNNER_TEMP', ['test ! -e ../side; touch ../side; test ! -e $RUNNER_TEMP/q; touch $RUNNER_TEMP/q; test ! -e $GITHUB_WORKSPACE/../../side2; touch $GITHUB_WORKSPACE/../../side2'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-nest', 'a step makes a nested git repo and a read-only folder', ['test ! -e nest; git init -q nest; touch nest/f; test ! -e ro; mkdir ro; touch ro/f; chmod 500 ro'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-xattr', 'a hard link to a tracked file', ['test "$(stat -c %h a.sh)" = 1; ln a.sh b.sh'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-case', 'rename only in case', ['ls; test -e A.txt; test ! -e a.txt'], {'A.txt': 'x\n'}, {'A.txt': None, 'a.txt': 'x\n'})
slot('i-nm', 'node_modules kept by the slot without reuse', ['test ! -e node_modules; mkdir node_modules; touch node_modules/x'], {'a.sh': 'x\n', '.gitignore': 'node_modules/\n'}, {'README': 'x\n'})
slot('i-side', 'a step makes ../side', ['test ! -e ../side; touch ../side'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-side2', 'a step makes ../../side', ['ls -la ../..; test ! -e ../../pjside; touch ../../pjside'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-tmp', 'RUNNER_TEMP', ['test ! -e $RUNNER_TEMP/q; touch $RUNNER_TEMP/q'], {'a.sh': 'x\n'}, {'README': 'x\n'})
slot('i-clone', 'a step clones beside the workspace', ['git clone -q . ../dep', 'ls ../dep'], {'a.sh': 'x\n'}, {'README': 'x\n'})
for _n, _g in (('dir', 'src'), ('slash', 'src/'), ('dot', './src/**'), ('brace', 'src/*.{txt,md}'), ('abs', '/src/**'), ('none', 'nope/**')):
    case('g-in-' + _n, 'inputs glob ' + _g, {W: one('      - run: for f in src/*; do ! grep bad $f || exit 1; done\n'), '.lci.yml': tc(inputs=f'["{_g}"]'), 'src/a.txt': 'a\n'}, {'src/a.txt': 'bad\n'})
case('t-jobjson', 'task_cache: toJSON(job)', {W: JS.replace('${{ job.workflow_sha }}', '${{ fromJSON(toJSON(job)).workflow_sha }}'), '.lci.yml': tc('ci.yml/rev'), 'src/a.txt': 'a\n'}, {'README': 'x\n'})
case('t-jobsha-step', 'task_cache: job.workflow_sha in a step, compared', {W: one('      - run: \'! grep -q "${{ job.workflow_sha }}" denied.txt\'\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n', 'denied.txt': '\n'}, {'README': 'x\n'})
case('l-packmgr', 'setup-node v5: packageManager npm added to package.json turns the cache on; no lock file', {W: one('      - uses: actions/setup-node@v5\n        with: {node-version: 22}\n      - run: echo ok\n'), '.lci.yml': tc(more='toolchains: local\n'), 'src/a.txt': 'a\n', 'package.json': '{"name":"x","version":"1.0.0"}\n'}, {'package.json': '{"name":"x","version":"1.0.0","packageManager":"npm@10.9.0"}\n'})
case('l-gosum', 'setup-go cache: true, go.mod removed', {W: one('      - uses: actions/setup-go@v5\n        with: {go-version-file: go.mod}\n      - run: echo ok\n'), '.lci.yml': tc(more='toolchains: local\n'), 'src/a.txt': 'a\n', 'go.mod': 'module x\n\ngo 1.22\n'}, {'go.mod': None})
case('l-mvnw', 'setup-java cache: gradle, build.gradle removed', {W: one("      - uses: actions/setup-java@v4\n        with: {distribution: temurin, java-version: 21, cache: gradle}\n      - run: echo lint ok\n"), '.lci.yml': tc(more='toolchains: local\n'), 'src/a.txt': 'a\n', 'build.gradle': '//\n'}, {'build.gradle': None})
case('l-uv', 'setup-uv: requirement in uv.toml / .python-version', {W: one("      - uses: astral-sh/setup-uv@v6\n        with: {python-version: ''}\n      - run: echo lint ok\n"), '.lci.yml': tc(more='toolchains: local\n'), 'src/a.txt': 'a\n', 'pyproject.toml': '[project]\nname="x"\nversion="1"\n'}, {'pyproject.toml': '[project]\nname="x"\nversion="1"\n[tool.uv]\nrequired-version = "==0.0.1"\n'})

case('min-tcglob', 'task_cache: an inputs glob with braces matches no file', {W: one('      - run: node --test web/sum.test.mjs\n'), 'web/sum.mjs': 'export const sum = (a, b) => a + b;\n',
     'web/sum.test.mjs': "import test from 'node:test';\nimport assert from 'node:assert';\nimport { sum } from './sum.mjs';\n\ntest('sum', () => assert.equal(sum(1, 2), 3));\n", '.lci.yml': tc(inputs='["web/**/*.{mjs,json}"]')}, {'web/sum.mjs': 'export const sum = (a, b) => a - b;\n'})
case('n-crlf-iso', 'npm-ci reuse --isolate: workspace bin with a CRLF shebang', dict(WS, **{'packages/cli/cli.js': ('x', '#!/usr/bin/env node\r\nconsole.log("DIFF::cli=ok")\r\n')}), {'README': 'x\n'}, args=['--isolate'])
case('f-event', '--failed --event workflow_dispatch after a push run: the kept leg has the result of the push', {W: 'on: [push, workflow_dispatch]\n' + SW.split('\n', 1)[1].replace('test ${{ matrix.os }}', 't ${{ matrix.db }}').replace('= good\n', '= good\n      - run: test "$GITHUB_EVENT_NAME" = push\n')}, a2=['--failed', '--event', 'workflow_dispatch'], a3=['--event', 'workflow_dispatch'])
case('g-callwith', '--rerun: the caller passes run_attempt as an input', {W: HEAD + 'jobs:\n  c:\n    uses: ./.github/workflows/w.yml\n    with:\n      db: ${{ github.run_attempt }}\n', '.github/workflows/w.yml': CASES['f-samecall']['base']['.github/workflows/w.yml'].replace('= good', '= 1')}, a2=['--rerun', 'last'])
CG = {W: HEAD + '''jobs:
  gen:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p gen && make -s gen/v.txt
  log:
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p log && echo ${{ github.run_id }} > log/r.txt
  use:
    needs: gen
    runs-on: ubuntu-latest
    steps:
      - run: grep -q good gen/v.txt
''', 'Makefile': 'gen/v.txt: src.txt\n\tcp src.txt $@\n', 'src.txt': 'good\n', '.gitignore': 'gen/\nlog/\n'}
case('z-same', 'leg cache: unchanged tree with a job that always runs', CG, lambda d, e: None, commit=False)
case('z-edit', 'leg cache: ignored generated file edited', CG, lambda d, e: open(os_.path.join(d, 'gen/v.txt'), 'w').write('bad\n'), commit=False)
case('z-del', 'leg cache: ignored generated folder removed', CG, lambda d, e: __import__('shutil').rmtree(os_.path.join(d, 'gen')), commit=False)
import os as os_
case('s-pipr', 'python3 -m pip install -rci/req.txt', {W: one('      - run: python3 -m pip download -q --no-deps -d "$RUNNER_TEMP/d" -rci/req.txt\n'), '.lci.yml': tc(), 'src/a.txt': 'a\n', 'ci/req.txt': 'iniconfig==2.0.0\n'}, {'ci/req.txt': 'iniconfig==99.0.0\n'})
