#!/usr/bin/env python3
"""Write the lb-* crash fixtures: 13 repositories, each with a green (-g) and a planted-red (-r) state.

Usage (from the repo root): python3 findings/lb_gen.py
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CO = '      - uses: actions/checkout@v5\n'
HEAD = 'name: ci\non: push\njobs:\n'


def job(name, steps, extra='', checkout=True):
    return f'  {name}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n{extra}    steps:\n' + (CO if checkout else '') + steps


def run(body, name=None):
    ind = '          '
    n = f'      - name: {name}\n        run: |\n' if name else '      - run: |\n'
    return n + ''.join(ind + l + '\n' for l in body.strip('\n').split('\n'))


R = {}

R['py'] = lambda red: {
    '.gitignore': '__pycache__/\n*.egg-info/\nbuild/\n',
    'calc/__init__.py': 'def add(a, b):\n    return a %s b\n' % ('-' if red else '+'),
    'tests/test_calc.py': 'import unittest\nfrom calc import add\n\n\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n',
    'wf': HEAD + job('test', '      - uses: actions/setup-python@v5\n        with:\n          python-version: "3.12"\n' + run('''
python -c "import sys; print('DIFF::py=%d.%d' % sys.version_info[:2])"
python -c "from calc import add; print('DIFF::add=%d' % add(2, 3))"
python -m unittest discover -s tests -t .''')) + job('lint', run('python3 -m compileall -q calc && echo "DIFF::lint=ok"'))}

NODE_PKG = {'name': 'lb-node', 'version': '1.0.0', 'private': True, 'dependencies': {'is-number': '7.0.0', 'ms': '2.1.3'}}


def node(red, lci):
    return {
        '.gitignore': 'node_modules/\n', '.lci.yml': lci,
        'package.json': json.dumps(NODE_PKG, indent=2) + '\n', 'package-lock.json': None,
        'index.js': "const ms = require('ms');\nexports.secs = (s) => ms(s) / %d;\n" % (100 if red else 1000),
        'test/a.test.js': "const t = require('node:test');\nconst a = require('node:assert');\nt('secs', () => a.equal(require('..').secs('2m'), 120));\n",
        'wf': HEAD + job('test', '      - uses: actions/setup-node@v4\n        with:\n          node-version: 20.18.1\n' + run('npm ci') + run('''
echo "DIFF::node=$(node -v)"
echo "DIFF::secs=$(node -p "require('.').secs('2m')")"
echo "DIFF::mods=$(ls node_modules | sort | xargs)"
node --test test/''')) + job('unused', '      - uses: actions/setup-node@v4\n        with:\n          node-version: 20.18.1\n' + run('npm ci') + run(
            'echo "DIFF::isnum=$(node -p "require(\'is-number\')(5)")"'))}


R['node'] = lambda red: node(red, 'reuse: [npm-ci]\n')
R['snap'] = lambda red: node(red, 'isolate: true\nreuse: [npm-ci, npm-ci-snapshot]\n')

R['go'] = lambda red: {
    '.gitignore': '/app\n', 'go.mod': 'module example.invalid/lb\n\ngo 1.21\n',
    'main.go': 'package main\n\nimport "fmt"\n\nfunc main() { fmt.Println("sum", Sum(1, 2, 3)) }\n',
    'sum.go': 'package main\n\nfunc Sum(v ...int) int {\n\tt := %d\n\tfor _, x := range v {\n\t\tt += x\n\t}\n\treturn t\n}\n' % (1 if red else 0),
    'sum_test.go': 'package main\n\nimport "testing"\n\nfunc TestSum(t *testing.T) {\n\tif Sum(1, 2) != 3 {\n\t\tt.Fatal("wrong", Sum(1, 2))\n\t}\n}\n',
    'wf': HEAD + job('build', '      - uses: actions/setup-go@v5\n        with:\n          go-version-file: go.mod\n          cache: false\n' + run('go build -o app .\necho "DIFF::out=$(./app)"')
                     + '      - uses: actions/upload-artifact@v4\n        with:\n          name: app\n          path: app\n')
    + job('test', '      - uses: actions/setup-go@v5\n        with:\n          go-version-file: go.mod\n          cache: false\n' + run('go vet ./...\ngo test ./...'))
    + job('use', '      - uses: actions/download-artifact@v4\n        with:\n          name: app\n          path: got\n' + run('chmod +x got/app\necho "DIFF::got=$(got/app)"'), '    needs: build\n', False)}

R['c'] = lambda red: {
    '.gitignore': '*.o\n/app\n',
    'Makefile': 'OBJ = main.o a.o b.o c.o\napp: $(OBJ)\n\t$(CC) -o $@ $(OBJ)\n%.o: %.c lib.h\n\t$(CC) -O2 -c -o $@ $<\ntest: app\n\t./app | grep -qx "total 6"\nclean:\n\trm -f app $(OBJ)\n',
    'lib.h': 'int a(void);\nint b(void);\nint c(void);\n', 'a.c': '#include "lib.h"\nint a(void) { return 1; }\n',
    'b.c': '#include "lib.h"\nint b(void) { return %d; }\n' % (3 if red else 2), 'c.c': '#include "lib.h"\nint c(void) { return 3; }\n',
    'main.c': '#include <stdio.h>\n#include "lib.h"\nint main(void) { printf("total %d\\n", a() + b() + c()); return 0; }\n',
    'wf': HEAD + job('build', run('make -j2 app\necho "DIFF::app=$(./app)"\nmake test'))}

R['svc'] = lambda red: {
    'check.sh': '#!/bin/bash\nset -e\nexec 3<>/dev/tcp/127.0.0.1/$1\nprintf "INCR n\\r\\nINCR n\\r\\n" >&3\nread -r a <&3\nread -r b <&3\nb=${b%%$\'\\r\'}\necho "DIFF::n=$b"\ntest "$b" = ":%d"\n' % (3 if red else 2),
    'wf': HEAD + job('redis', run('bash check.sh ${{ job.services.redis.ports[6379] }}'),
                     '    services:\n      redis:\n        image: redis:7-alpine\n        ports: ["6379/tcp"]\n        options: --health-cmd "redis-cli ping" --health-interval 1s --health-retries 20\n')}

R['ctr'] = lambda red: {
    '.gitignore': '/out/\n', 'words.txt': 'b\na\nc\n%s' % ('a\n' if red else ''),
    'wf': HEAD + job('box', run('mkdir -p out\nsort words.txt > out/sorted\necho "DIFF::id=$(. /etc/os-release; echo $ID)"\necho "DIFF::lines=$(wc -l < out/sorted)"\ntest -z "$(uniq -d out/sorted)"'),
                     '    container: alpine:3.20\n    defaults:\n      run:\n        shell: sh\n')}

R['art'] = lambda red: {
    '.gitignore': '/dist/\n/got/\n', 'src/a.txt': 'one\n', 'src/b.txt': 'two%s\n' % (' x' if red else ''), 'sums': None,
    'wf': HEAD + job('build', run('mkdir -p dist\ncp src/*.txt dist/\nfor i in $(seq 40); do echo "$i" > "dist/n$i.txt"; done')
                     + '      - uses: actions/upload-artifact@v4\n        with:\n          name: dist\n          path: dist\n')
    + job('check', '      - uses: actions/download-artifact@v4\n        with:\n          name: dist\n          path: got\n' + run('''
echo "DIFF::files=$(ls got | wc -l)"
echo "DIFF::b=$(cat got/b.txt)"
cat got/a.txt got/b.txt | tr -d '\\n' | grep -qx onetwo'''), '    needs: build\n')}

R['cache'] = lambda red: {
    '.gitignore': '/.deps/\n', '.lci.yml': 'actions_cache: persist\n', 'deps.lock': 'v1 %s\n' % ('red' if red else 'green'),
    'get.sh': 'mkdir -p .deps\nfor i in $(seq 60); do head -c 20000 /dev/urandom > .deps/$i.bin; done\necho %s > .deps/name\n(cd .deps && sha256sum *.bin > SUMS)\n' % ('bda' if red else 'abc'),
    'wf': HEAD + job('fill', '      - id: c\n        uses: actions/cache@v4\n        with:\n          path: .deps\n          key: lb-${{ hashFiles(\'deps.lock\') }}\n'
                     '      - if: steps.c.outputs.cache-hit != \'true\'\n        run: bash get.sh\n' + run('(cd .deps && sha256sum --quiet -c SUMS)\necho "DIFF::fill=$(cat .deps/name)"'))
    + job('use', '      - uses: actions/cache/restore@v4\n        with:\n          path: .deps\n          key: lb-${{ hashFiles(\'deps.lock\') }}\n          fail-on-cache-miss: true\n'
          + run('(cd .deps && sha256sum --quiet -c SUMS)\necho "DIFF::files=$(ls .deps | wc -l)"\ngrep -qx abc .deps/name'), '    needs: fill\n')}

R['tsk'] = lambda red: {
    '.lci.yml': 'task_cache:\n  - job: ci.yml/unit\n    inputs: ["src/**", "t/**"]\n    tools: ["bash"]\n  - job: ci.yml/docs\n    inputs: ["docs/**"]\n',
    'src/f.sh': 'f() { echo $(( $1 %s 2 )); }\n' % ('+' if red else '*'), 't/run.sh': '. src/f.sh\ntest "$(f 5)" = 10\n', 'docs/a.md': '# a\n',
    'wf': HEAD + job('unit', run('. src/f.sh; echo "DIFF::f=$(f 5)"\nbash t/run.sh')) + job('docs', run('grep -q "# a" docs/a.md && echo "DIFF::docs=ok"'))}

R['git'] = lambda red: {
    '.lci.yml': 'isolate: true\n', 'VERSION': '1.0.0\n', 'n.txt': '%d\n' % (2 if red else 1),
    'wf': HEAD + job('bump', run('''
git config --global user.name lb-bot
git config --global user.email lb-bot@example.invalid
echo 1.0.1 > VERSION
git commit -qam bump
git tag v1.0.1
git switch -qc rel
echo "DIFF::branches=$(git branch --format='%(refname:short)' | grep -c .)"
echo "DIFF::tags=$(git tag | xargs)"''') + run('''
echo "DIFF::last=$(git log -1 --format='%s %an')"
echo "DIFF::dirty=$(git status --porcelain | wc -l)"
echo "DIFF::stash=$(git stash list | wc -l)"
echo "DIFF::tracked=$(git ls-files | wc -l)"
test "$(cat n.txt)" = 1''')) + job('view', run('echo "DIFF::v=$(cat VERSION)"\necho "DIFF::t=$(git tag | wc -l)"\ntest "$(cat VERSION)" = 1.0.0'), '    needs: bump\n')}

R['mat'] = lambda red: {
    '.gitignore': '/o-*\n', '.lci.yml': 'parallel: 3\nreuse: [duplicate-legs]\n', 'm.sh': 'echo $(( $1 * $1 ))\n',
    'wf': HEAD + job('sq', run('''
bash m.sh ${{ matrix.n }} > o-${{ matrix.n }}
echo "DIFF::sq=$(cat o-${{ matrix.n }})"
echo "$RUNNER_TEMP" > "$RUNNER_TEMP/x-${{ matrix.n }}"
echo "DIFF::temp=$(ls "$RUNNER_TEMP" | grep -c '^x-')"
test "$(cat o-${{ matrix.n }})" -lt %d''' % (16 if red else 99)), '    strategy:\n      fail-fast: false\n      matrix:\n        n: [2, 3, 4, 5]\n')
    + job('same', run('echo "DIFF::same=ok"'), '    strategy:\n      matrix:\n        k: [a, b]\n') + job('end', run('echo "DIFF::end=ok"'), '    needs: [sq, same]\n', False)}

R['rem'] = lambda red: {
    '.lci.yml': 'remote_actions: true\n', 'num.txt': '%d\n' % (8 if red else 7),
    'wf': HEAD + job('act', '      - id: a\n        uses: sankalphs/lci-difftest/js@fx/lb-lib\n        with:\n          file: num.txt\n      - uses: sankalphs/lci-difftest/comp@fx/lb-lib\n        with:\n          n: ${{ steps.a.outputs.n }}\n')}


def lock():
    import subprocess, tempfile
    with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as d:
        open(d + '/package.json', 'w').write(json.dumps(NODE_PKG, indent=2) + '\n')
        subprocess.run(['npm', 'install', '--package-lock-only', '--no-audit', '--no-fund'], cwd=d, check=True, capture_output=True)
        return open(d + '/package-lock.json').read()


def write(name, files):
    d = os.path.join(ROOT, 'fixtures', name)
    for p, c in files.items():
        if c is None:
            continue
        q = os.path.join(d, '.github/workflows/ci.yml' if p == 'wf' else p)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w').write(c)


if __name__ == '__main__':
    lk = lock()
    for k, f in R.items():
        for red in (False, True):
            fs = f(red)
            if 'package.json' in fs:
                fs['package-lock.json'] = lk
            write(f'lb-{k}-' + ('r' if red else 'g'), fs)
    write('lb-lib', {
        'js/action.yml': 'name: js\ninputs:\n  file:\n    required: true\noutputs:\n  n:\n    description: n\nruns:\n  using: node20\n  main: main.js\n  post: post.js\n',
        'js/main.js': "const fs = require('fs');\nconst n = fs.readFileSync(process.env.INPUT_FILE, 'utf8').trim();\nfs.appendFileSync(process.env.GITHUB_OUTPUT, `n=${n}\\n`);\nconsole.log(`DIFF::n=${n}`);\n",
        'js/post.js': "console.log('DIFF::post=ran');\n",
        'comp/action.yml': 'name: comp\ninputs:\n  n:\n    required: true\nruns:\n  using: composite\n  steps:\n    - shell: bash\n      run: bash "$GITHUB_ACTION_PATH/chk.sh" "${{ inputs.n }}"\n',
        'comp/chk.sh': 'echo "DIFF::odd=$(( $1 % 2 ))"\ntest $(( $1 % 2 )) = 1\n'})
