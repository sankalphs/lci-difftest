#!/usr/bin/env python3
"""MT: 12 small codebases with a deterministic history each, and the .lci.yml variants to run them with.

mt_gen.py write            writes fixtures/mt-h-<name>/ (the tree of state 1)
FX[name] = {'tc': task_cache entries, 'states': [(label, {path: text | None | ('x', text)}), ...]}; a state is a patch on the one before.
variants(seed, n) = single keys, then n random pairs of keys (random.Random(seed)).
"""
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = '    runs-on: ubuntu-latest\n    timeout-minutes: 5\n'
CO = '      - uses: actions/checkout@v5\n'
LOCK = json.load(open(os.path.join(ROOT, 'findings', 'mt_locks.json'))) if os.path.exists(os.path.join(ROOT, 'findings', 'mt_locks.json')) else {}
FX = {}


def fx(name, tc, *states):
    FX[name] = {'tc': tc, 'states': list(states)}


# 1 Node: npm ci in four jobs, matrix, artifact between jobs
def pkg(num):
    return json.dumps({'name': 'mt-node', 'version': '1.0.0', 'private': True, 'scripts': {'test': 'node --test test/range.test.js'},
                       'dependencies': {'is-number': num}, 'devDependencies': {'semver': '7.6.0'}}, indent=2) + '\n'


NODE_WF = '''name: node
on: push
jobs:
  lint:
''' + T + '''    steps:
''' + CO + '''      - uses: actions/setup-node@v5
        with: {node-version: 22}
      - run: npm ci
      - run: node scripts/lint.js
  test:
''' + T + '''    strategy:
      fail-fast: false
      matrix: {node: [22, 24]}
    steps:
''' + CO + '''      - uses: actions/setup-node@v5
        with: {node-version: "${{ matrix.node }}"}
      - run: npm ci
      - run: npm test
  build:
    needs: test
''' + T + '''    steps:
''' + CO + '''      - uses: actions/setup-node@v5
        with: {node-version: 22}
      - run: npm ci --omit=dev
      - run: node scripts/build.js && echo "DIFF::mods=$(ls node_modules | tr '\\n' ' ')"
      - uses: actions/upload-artifact@v4
        with: {name: dist, path: dist, if-no-files-found: error}
  e2e:
    needs: build
''' + T + '''    steps:
      - uses: actions/download-artifact@v5
        with: {name: dist, path: dist}
      - run: |
          echo "DIFF::out=$(node dist/app.js 5)"
          test "$(node dist/app.js 5)" = "5 is in range"
'''
fx('node', [{'job': 'node.yml/lint', 'inputs': ['src/**', 'scripts/**', 'package*.json']},
            {'job': 'node.yml/test', 'inputs': ['src/**', 'test/**', 'package*.json']}],
   ('good', {'.github/workflows/node.yml': NODE_WF, '.gitignore': 'node_modules/\ndist/\n', 'package.json': pkg('7.0.0'),
             'package-lock.json': LOCK.get('node1', ''),
             'src/range.js': "const isNumber = require('is-number');\nconst {MAX} = require('./limits');\nexports.inRange = (x) => isNumber(x) && Number(x) >= 0 && Number(x) <= MAX;\n",
             'src/limits.js': 'exports.MAX = 10;\n',
             'src/app.js': "const {inRange} = require('./range');\nconst x = process.argv[2];\nconsole.log(`${x} is ${inRange(x) ? 'in' : 'out of'} range`);\n",
             'scripts/lint.js': "const fs = require('fs');\nconst semver = require('semver');\nif (!semver.valid(require('../package.json').version)) process.exit(3);\nfor (const f of fs.readdirSync('src')) if (/^var /m.test(fs.readFileSync('src/' + f, 'utf8'))) { console.error(f + ': no var'); process.exit(1); }\n",
             'scripts/build.js': "const fs = require('fs');\nfs.rmSync('dist', {recursive: true, force: true});\nfs.mkdirSync('dist');\nfor (const f of fs.readdirSync('src')) fs.copyFileSync('src/' + f, 'dist/' + f);\nfs.cpSync('node_modules/is-number', 'dist/node_modules/is-number', {recursive: true});\n",
             'test/range.test.js': "const test = require('node:test');\nconst assert = require('node:assert');\nconst {inRange} = require('../src/range');\ntest('in', () => { assert(inRange(10)); assert(!inRange(11)); assert(!inRange('a')); });\n"}),
   ('bug', {'src/range.js': "const isNumber = require('is-number');\nvar {MAX} = require('./limits');\nexports.inRange = (x) => isNumber(x) && Number(x) >= 0 && Number(x) < MAX;\n"}),
   ('fix', {'src/range.js': "const isNumber = require('is-number');\nconst {MAX} = require('./limits');\nexports.inRange = (x) => isNumber(x) && Number(x) >= 0 && Number(x) <= MAX;\n"}),
   ('dep-no-lock', {'package.json': pkg('6.0.0')}),
   ('dep-lock', {'package-lock.json': LOCK.get('node2', '')}),
   ('dep-unused-dev', {'package.json': pkg('6.0.0').replace(',\n  "devDependencies": {\n    "semver": "7.6.0"\n  }', ''), 'package-lock.json': LOCK.get('node3', '')}),
   ('rename-only', {'src/limits.js': None, 'src/limit.js': 'exports.MAX = 10;\n'}))

# 2 Python: venv, requirements, matrix, data file
PY_WF = '''name: py
on: push
jobs:
  test:
''' + T + '''    strategy:
      fail-fast: false
      matrix: {python: ["3.12", "3.13"]}
    steps:
''' + CO + '''      - uses: actions/setup-python@v6
        with: {python-version: "${{ matrix.python }}"}
      - run: pip install -q -r requirements.txt
      - run: python -m unittest discover -s tests
      - run: echo "DIFF::py=$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
  compile:
''' + T + '''    steps:
''' + CO + '''      - uses: actions/setup-python@v6
        with: {python-version: "3.12"}
      - run: python -m compileall -q src && echo "DIFF::pkgs=$(pip list --format=freeze | grep -c -E '^(iniconfig|packaging)==')"
'''
PYT = "import json, os, pathlib, sys, unittest\nsys.path.insert(0, 'src')\nfrom conf import load\nDATA = json.loads((pathlib.Path(__file__).parent / 'data' / 'cases.json').read_text())\n\n\nclass T(unittest.TestCase):\n    def test_cases(self):\n        for text, want in DATA:\n            self.assertEqual(load(text), want)\n"
fx('py', [{'job': 'py.yml/test', 'inputs': ['src/**', 'tests/**', 'requirements.txt', '!**/__pycache__/**']},
          {'job': 'py.yml/compile', 'inputs': ['src/**', '!**/__pycache__/**']}],
   ('good', {'.github/workflows/py.yml': PY_WF, '.gitignore': '__pycache__/\n*.pyc\n', 'requirements.txt': 'iniconfig==2.0.0\npackaging==24.0\n',
             'src/conf.py': "import io\nfrom iniconfig import IniConfig\nfrom packaging.version import Version\n\n\ndef load(text):\n    cfg = IniConfig('x', data=text)\n    return str(Version(cfg['a']['v']))\n",
             'tests/test_conf.py': PYT, 'tests/data/cases.json': '[["[a]\\nv=1.0", "1.0"], ["[a]\\nv=v2", "2"]]\n'}),
   ('bug', {'src/conf.py': "import io\nfrom iniconfig import IniConfig\nfrom packaging.version import Version\n\n\ndef load(text):\n    cfg = IniConfig('x', data=text)\n    return Version(cfg['a']['v'])\n"}),
   ('fix', {'src/conf.py': "from iniconfig import IniConfig\nfrom packaging.version import Version\n\n\ndef load(text):\n    cfg = IniConfig('x', data=text)\n    return str(Version(cfg['a']['v']))\n"}),
   ('dep-removed', {'requirements.txt': 'iniconfig==2.0.0\n'}),
   ('dep-back', {'requirements.txt': 'iniconfig==2.0.0\npackaging==24.1\n', '.github/workflows/py.yml': PY_WF.replace('discover -s tests', 'discover -s tests -v')}),
   ('rename-only', {'tests/data/cases.json': None, 'tests/data/Cases.json': '[["[a]\\nv=1.0", "1.0"], ["[a]\\nv=v2", "2"]]\n'}))

# 3 Go: module, embed, codegen with dirty check, file mode
GO_WF = '''name: go
on: push
jobs:
  test:
''' + T + '''    strategy:
      matrix: {pkg: [calc, words]}
    steps:
''' + CO + '''      - uses: actions/setup-go@v6
        with: {go-version-file: go.mod, cache: false}
      - run: go vet ./${{ matrix.pkg }} && go test ./${{ matrix.pkg }}
  gen:
''' + T + '''    steps:
''' + CO + '''      - uses: actions/setup-go@v6
        with: {go-version-file: go.mod, cache: false}
      - run: go generate ./...
      - run: git diff --exit-code && test -z "$(git status --porcelain)"
  build:
    needs: [test, gen]
''' + T + '''    outputs:
      size: ${{ steps.b.outputs.kind }}
    steps:
''' + CO + '''      - uses: actions/setup-go@v6
        with: {go-version-file: go.mod, cache: false}
      - id: b
        run: |
          go build -o bin/app .
          echo "DIFF::app=$(./bin/app)"
          echo "kind=$(./bin/app | wc -w)" >> "$GITHUB_OUTPUT"
  report:
    needs: [build, gen]
    if: always()
''' + T + '''    steps:
      - run: echo "DIFF::r=${{ needs.build.result }} ${{ needs.gen.result }} ${{ needs.build.outputs.size }}"
'''
GEN = '#!/bin/sh\n# makes words/list.txt from words.src\nsort -u ../words.src > list.txt\n'
fx('go', [{'job': 'go.yml/test', 'inputs': ['go.mod', '**/*.go', 'words/list.txt']},
          {'job': 'go.yml/build', 'inputs': ['go.mod', '**/*.go', 'words/list.txt']},
          {'job': 'go.yml/report', 'inputs': ['go.mod']}],
   ('good', {'.github/workflows/go.yml': GO_WF, '.gitignore': 'bin/\n', 'go.mod': 'module example.com/app\n\ngo 1.24\n',
             'main.go': 'package main\n\nimport (\n\t"fmt"\n\n\t"example.com/app/calc"\n\t"example.com/app/words"\n)\n\nfunc main() { fmt.Println(calc.Add(1, 2), words.First()) }\n',
             'calc/calc.go': 'package calc\n\nfunc Add(a, b int) int { return a + b }\n',
             'calc/calc_test.go': 'package calc\n\nimport "testing"\n\nfunc TestAdd(t *testing.T) {\n\tif Add(2, 2) != 4 {\n\t\tt.Fatal("add")\n\t}\n}\n',
             'words/words.go': 'package words\n\nimport (\n\t_ "embed"\n\t"strings"\n)\n\n//go:generate ../tools/gen.sh\n\n//go:embed list.txt\nvar list string\n\nfunc First() string { return strings.Fields(list)[0] }\n',
             'words/words_test.go': 'package words\n\nimport "testing"\n\nfunc TestFirst(t *testing.T) {\n\tif First() != "apple" {\n\t\tt.Fatal(First())\n\t}\n}\n',
             'words/list.txt': 'apple\nbanana\n', 'words.src': 'banana\napple\n', 'tools/gen.sh': ('x', GEN)}),
   ('gen-stale', {'words.src': 'banana\napple\ncherry\n'}),
   ('gen-fix', {'words/list.txt': 'apple\nbanana\ncherry\n'}),
   ('mode-only', {'tools/gen.sh': GEN}),
   ('mode-back-embed-bug', {'tools/gen.sh': ('x', GEN), 'words.src': 'banana\nangle\napple\ncherry\n', 'words/list.txt': 'angle\napple\nbanana\ncherry\n'}),
   ('fix-dep', {'words.src': 'banana\napple\ncherry\n', 'words/list.txt': 'apple\nbanana\ncherry\n', 'go.mod': 'module example.com/app\n\ngo 1.25\n'}))

# 4 Rust: cargo with actions/cache of target, build script
RS_WF = '''name: rust
on: push
jobs:
  test:
''' + T + '''    steps:
''' + CO + '''      - uses: actions/cache@v4
        with:
          path: target
          key: mt-rs-${{ hashFiles('Cargo.lock', 'Cargo.toml') }}
      - run: cargo test -q --offline
      - run: cargo run -q --offline > out.txt; echo "DIFF::out=$(cat out.txt)"
'''
fx('rust', [{'job': 'rust.yml/test', 'inputs': ['**/*.rs', 'Cargo.*', 'schema.txt']}],
   ('good', {'.github/workflows/rust.yml': RS_WF, '.gitignore': 'target/\nout.txt\n', 'Cargo.toml': '[package]\nname = "mt"\nversion = "0.1.0"\nedition = "2021"\n',
             'Cargo.lock': 'version = 3\n\n[[package]]\nname = "mt"\nversion = "0.1.0"\n', 'schema.txt': 'id name\n',
             'build.rs': 'fn main() {\n    println!("cargo:rerun-if-changed=schema.txt");\n    let n = std::fs::read_to_string("schema.txt").unwrap().split_whitespace().count();\n    println!("cargo:rustc-env=COLS={}", n);\n}\n',
             'src/main.rs': 'fn cols() -> usize {\n    env!("COLS").parse().unwrap()\n}\n\nfn main() {\n    println!("{} {}", env!("CARGO_PKG_VERSION"), cols());\n}\n\n#[test]\nfn two() {\n    assert_eq!(cols(), 2);\n}\n'}),
   ('schema-bug', {'schema.txt': 'id name age\n'}),
   ('fix', {'schema.txt': 'id nick\n'}),
   ('version', {'Cargo.toml': '[package]\nname = "mt"\nversion = "0.2.0"\nedition = "2021"\n', 'Cargo.lock': 'version = 3\n\n[[package]]\nname = "mt"\nversion = "0.2.0"\n'}),
   ('delete-only', {'schema.txt': None}))

# 5 C with make: objects in actions/cache with restore-keys, header change
C_WF = '''name: c
on: push
jobs:
  build:
''' + T + '''    steps:
''' + CO + '''      - uses: actions/cache@v4
        id: c
        with:
          path: obj
          key: mt-c-${{ hashFiles('src/*.c') }}
          restore-keys: mt-c-
      - run: make -s && ./app && echo "DIFF::app=$(./app)"
      - uses: actions/upload-artifact@v4
        with: {name: app, path: app}
  check:
    needs: build
''' + T + '''    steps:
      - uses: actions/download-artifact@v5
        with: {name: app}
      - run: chmod +x app && test "$(./app)" = 42
'''
fx('c', [],
   ('good', {'.github/workflows/c.yml': C_WF, '.gitignore': 'obj/\napp\n', 'Makefile': 'app: obj/main.o obj/n.o\n\tcc -o $@ $^\nobj/%.o: src/%.c src/n.h\n\t@mkdir -p obj\n\tcc -Wall -Werror -c -o $@ $<\n',
             'src/n.h': 'int n(void);\n#define N 42\n', 'src/n.c': '#include "n.h"\nint n(void) { return N; }\n',
             'src/main.c': '#include <stdio.h>\n#include "n.h"\nint main(void) { printf("%d\\n", n()); return 0; }\n'}),
   ('bug-header', {'src/n.h': 'int n(void);\n#define N 41\n'}),
   ('fix-header', {'src/n.h': 'int n(void);\n#define N 42\n'}),
   ('source', {'src/n.c': '#include "n.h"\nint n(void) { int unused; return N; }\n'}),
   ('fix-source', {'src/n.c': '#include "n.h"\nint n(void) { return N + 0; }\n'}))

# 6 Monorepo: dynamic matrix from the folders
MONO_WF = '''name: mono
on: push
jobs:
  list:
''' + T + '''    outputs:
      pkgs: ${{ steps.l.outputs.pkgs }}
    steps:
''' + CO + '''      - id: l
        run: echo "pkgs=$(ls packages | jq -Rnc '[inputs]')" >> "$GITHUB_OUTPUT"
  test:
    needs: list
''' + T + '''    strategy:
      fail-fast: false
      matrix: {pkg: "${{ fromJSON(needs.list.outputs.pkgs) }}"}
    defaults: {run: {working-directory: "packages/${{ matrix.pkg }}"}}
    steps:
''' + CO + '''      - run: ./test.sh
      - run: 'echo "DIFF::pkg_${{ matrix.pkg }}=$(cat name)"'
  gate:
    needs: [list, test]
    if: ${{ !cancelled() }}
''' + T + '''    steps:
      - run: echo "DIFF::gate=${{ needs.test.result }}"; test "${{ needs.test.result }}" = success
'''
SH = ('x', '#!/bin/bash\nset -e\n. ../../lib/common.sh\ncheck "$(cat name)"\n')
fx('mono', [{'job': 'mono.yml/list', 'inputs': ['packages/**']}, {'job': 'mono.yml/test', 'inputs': ['packages/**', 'lib/**']},
            {'job': 'mono.yml/gate', 'inputs': ['packages/**']}],
   ('good', {'.github/workflows/mono.yml': MONO_WF, 'lib/common.sh': 'check() { [[ $1 =~ ^[a-z]+$ ]] || { echo "bad name $1"; exit 4; }; }\n',
             'packages/alpha/name': 'alpha\n', 'packages/alpha/test.sh': SH, 'packages/beta/name': 'beta\n', 'packages/beta/test.sh': SH}),
   ('bad-package', {'packages/gamma/name': 'Gamma1\n', 'packages/gamma/test.sh': SH}),
   ('fix', {'packages/gamma/name': 'gamma\n'}),
   ('lib-change', {'lib/common.sh': 'check() { [[ $1 =~ ^[a-z]{5}$ ]] || { echo "bad name $1"; exit 4; }; }\n'}),
   ('remove-package', {'packages/beta/name': None, 'packages/beta/test.sh': None}),
   ('mode-only', {'packages/alpha/test.sh': SH[1]}))

# 7 Reusable workflow calls with inputs, outputs and a matrix
CALL_WF = '''name: call
on: push
jobs:
  a:
    uses: ./.github/workflows/unit.yml
    with: {level: 2}
  m:
    strategy: {fail-fast: false, matrix: {level: [1, 3]}}
    uses: ./.github/workflows/unit.yml
    with: {level: "${{ matrix.level }}"}
  end:
    needs: [a, m]
    if: always()
''' + T + '''    steps:
      - run: echo "DIFF::end=${{ needs.a.result }} ${{ needs.a.outputs.sum }} ${{ needs.m.result }}"
      - run: test "${{ needs.a.outputs.sum }}" = 4
'''
UNIT = '''name: unit
on:
  workflow_call:
    inputs:
      level: {type: number, required: true}
      mode: {type: string, default: plain}
    outputs:
      sum: {value: "${{ jobs.calc.outputs.sum }}"}
jobs:
  calc:
''' + T + '''    outputs: {sum: "${{ steps.s.outputs.sum }}"}
    steps:
''' + CO + '''      - id: s
        env: {MODE: "${{ inputs.mode }}"}
        run: ./calc.sh ${{ inputs.level }} >> "$GITHUB_OUTPUT"
      - run: echo "DIFF::sum_${{ inputs.level }}=${{ steps.s.outputs.sum }}"
  check:
    needs: calc
    if: inputs.level > 1
''' + T + '''    steps:
      - run: test "${{ needs.calc.outputs.sum }}" -gt 3
'''
fx('call', [{'job': 'call.yml/end', 'inputs': ['calc.sh']}],
   ('good', {'.github/workflows/call.yml': CALL_WF, '.github/workflows/unit.yml': UNIT,
             'calc.sh': ('x', '#!/bin/sh\n[ "$MODE" = plain ] || exit 7\necho "sum=$(($1 * 2))"\n')}),
   ('bug', {'calc.sh': ('x', '#!/bin/sh\n[ "$MODE" = plain ] || exit 7\necho "sum=$(($1 + 1))"\n')}),
   ('fix', {'calc.sh': ('x', '#!/bin/sh\n[ "$MODE" = plain ] || exit 7\necho "sum=$(($1 + $1))"\n')}),
   ('default-change', {'.github/workflows/unit.yml': UNIT.replace('default: plain', 'default: fancy')}),
   ('output-gone', {'.github/workflows/unit.yml': UNIT.replace('    outputs:\n      sum: {value: "${{ jobs.calc.outputs.sum }}"}\n', '')}))

# 8 Release: version outputs, artifacts, gated publish
REL_WF = '''name: release
on: push
jobs:
  version:
''' + T + '''    outputs:
      v: ${{ steps.v.outputs.v }}
      pre: ${{ contains(steps.v.outputs.v, '-') }}
    steps:
''' + CO + '''      - id: v
        run: echo "v=$(cat VERSION)" >> "$GITHUB_OUTPUT"
  notes:
''' + T + '''    steps:
''' + CO + '''      - run: grep -q "^## $(cat VERSION)$" CHANGELOG.md
  package:
    needs: version
''' + T + '''    strategy: {matrix: {kind: [src, doc]}}
    steps:
''' + CO + '''      - run: mkdir -p out && tar cf "out/${{ matrix.kind }}-${{ needs.version.outputs.v }}.tar" ${{ matrix.kind }}
      - uses: actions/upload-artifact@v4
        with: {name: "pkg-${{ matrix.kind }}", path: out/*.tar, if-no-files-found: error}
  publish:
    needs: [version, notes, package]
    if: needs.version.outputs.pre == 'false'
''' + T + '''    steps:
      - uses: actions/download-artifact@v5
        with: {pattern: pkg-*, merge-multiple: true, path: in}
      - run: |
          echo "DIFF::files=$(ls in | tr '\\n' ' ')"
          test "$(ls in | wc -l)" = 2
          tar tf "in/src-${{ needs.version.outputs.v }}.tar" | grep -q src/main.txt
'''
fx('release', [{'job': 'release.yml/version', 'inputs': ['VERSION']}, {'job': 'release.yml/notes', 'inputs': ['VERSION', 'CHANGELOG.md']}],
   ('good', {'.github/workflows/release.yml': REL_WF, '.gitignore': 'out/\nin/\n', 'VERSION': '1.0.0\n', 'CHANGELOG.md': '# Changes\n## 1.0.0\n- first\n',
             'src/main.txt': 'main\n', 'doc/index.txt': 'doc\n'}),
   ('no-notes', {'VERSION': '1.1.0\n'}),
   ('notes', {'CHANGELOG.md': '# Changes\n## 1.1.0\n- more\n## 1.0.0\n- first\n'}),
   ('pre', {'VERSION': '1.2.0-rc1\n', 'CHANGELOG.md': '# Changes\n## 1.2.0-rc1\n- rc\n## 1.1.0\n- more\n'}),
   ('rename-only', {'VERSION': '1.2.0\n', 'CHANGELOG.md': '# Changes\n## 1.2.0\n- rc\n', 'src/main.txt': None, 'src/start.txt': 'main\n'}))

# 9 Services and a container job
SVC_WF = '''name: svc
on: push
jobs:
  redis:
''' + T + '''    services:
      cache:
        image: redis:7-alpine
        ports: ["6379"]
        options: --health-cmd "redis-cli ping" --health-interval 2s --health-timeout 2s --health-retries 15
    steps:
''' + CO + '''      - env: {PORT: "${{ job.services.cache.ports['6379'] }}"}
        run: python3 app/check.py
  box:
''' + T + '''    container: python:3.12-slim
    steps:
''' + CO + '''      - run: python app/pure.py
      - run: echo "DIFF::where=$(python -c 'import sys; print(sys.version_info[1])')"
'''
CHK = 'import os, socket\ns = socket.create_connection(("127.0.0.1", int(os.environ["PORT"])))\ns.sendall(open("app/cmd.txt", "rb").read().replace(b"\\n", b"\\r\\n"))\nr = s.recv(100)\nprint("DIFF::reply=" + r.decode().strip().replace("\\r\\n", "|"))\nassert not r.startswith(b"-"), r\n'
fx('svc', [{'job': 'svc.yml/redis', 'inputs': ['app/**']}, {'job': 'svc.yml/box', 'inputs': ['app/**']}],
   ('good', {'.github/workflows/svc.yml': SVC_WF, 'app/check.py': CHK, 'app/cmd.txt': 'SET a 1\n', 'app/pure.py': 'assert sum([1, 2]) == 3\n'}),
   ('bug', {'app/cmd.txt': 'SETT a 1\n'}),
   ('fix', {'app/cmd.txt': 'SET a 2\n'}),
   ('image', {'.github/workflows/svc.yml': SVC_WF.replace('python:3.12-slim', 'python:3.12-alpine')}),
   ('delete-only', {'app/pure.py': None}))

# 10 Local composite and JavaScript action, vars, step env, matrix keys that no step reads
ACT_WF = '''name: act
on: push
env: {REGION: eu}
jobs:
  use:
''' + T + '''    name: use ${{ matrix.label }}
    strategy: {fail-fast: false, matrix: {label: [one, two], strict: [true]}}
    env: {STAGE: "${{ vars.STAGE || 'dev' }}"}
    steps:
''' + CO + '''      - id: g
        uses: ./actions/greet
        with: {who: "${{ env.REGION }}"}
      - uses: ./actions/js
        with: {text: "${{ steps.g.outputs.text }}"}
      - run: echo "DIFF::stage=$STAGE $REGION"; test "$STAGE" = dev
        env: {REGION: us}
  dup:
''' + T + '''    name: dup ${{ matrix.label }}
    strategy: {fail-fast: false, matrix: {label: [one, two]}}
    outputs: {o: "${{ steps.o.outputs.o }}"}
    steps:
''' + CO + '''      - id: o
        run: echo "o=$(cat word.txt)" >> "$GITHUB_OUTPUT"; test "$(cat word.txt)" != bad
  after:
    needs: dup
    if: always()
''' + T + '''    steps: [{run: 'echo "DIFF::after=${{ needs.dup.result }} ${{ needs.dup.outputs.o }}"'}]
'''
JS = "const t = process.env.INPUT_TEXT;\nconsole.log('DIFF::js=' + t);\nif (!t.startsWith('hello')) { console.log('::error::bad ' + t); process.exitCode = 1; }\n"
GREET = 'name: greet\ninputs: {who: {required: true}}\noutputs: {text: {value: "${{ steps.s.outputs.text }}"}}\nruns:\n  using: composite\n  steps:\n    - id: s\n      shell: bash\n      run: echo "text=hello $WHO" >> "$GITHUB_OUTPUT"\n      env: {WHO: "${{ inputs.who }}"}\n'
fx('act', [{'job': 'act.yml/dup', 'inputs': ['word.txt']}, {'job': 'act.yml/use', 'inputs': ['actions/**']}, {'job': 'act.yml/after', 'inputs': ['word.txt']}],
   ('good', {'.github/workflows/act.yml': ACT_WF, 'word.txt': 'fine\n', 'actions/greet/action.yml': GREET,
             'actions/js/action.yml': 'name: js\ninputs: {text: {required: true}}\nruns: {using: node24, main: index.js}\n', 'actions/js/index.js': JS}),
   ('bug-action', {'actions/greet/action.yml': GREET.replace('hello $WHO', 'bye $WHO')}),
   ('fix-bad-word', {'actions/greet/action.yml': GREET, 'word.txt': 'bad\n'}),
   ('word', {'word.txt': 'good\n'}),
   ('rename-only', {'actions/js/index.js': None, 'actions/js/main.js': JS}))

# 11 A download cache with restore-keys that lives over several runs
CACHE_WF = '''name: cache
on: push
jobs:
  deps:
    needs: look
''' + T + '''    outputs: {hit: "${{ steps.c.outputs.cache-hit }}"}
    steps:
''' + CO + '''      - id: c
        uses: actions/cache@v4
        with:
          path: |
            vendor
            ${{ github.workspace }}/meta
          key: mt-dl-v1-${{ hashFiles('deps.txt') }}
          restore-keys: mt-dl-v1-
      - run: |
          echo "DIFF::hit=${{ steps.c.outputs.cache-hit }}"
          echo "DIFF::before=$(ls vendor 2>/dev/null | tr '\\n' ' ')"
      - if: steps.c.outputs.cache-hit != 'true'
        run: ./fetch.sh
      - run: ./verify.sh
  use:
    needs: deps
''' + T + '''    steps:
''' + CO + '''      - uses: actions/cache/restore@v4
        with:
          path: |
            vendor
            ${{ github.workspace }}/meta
          key: mt-dl-v1-${{ hashFiles('deps.txt') }}
          fail-on-cache-miss: true
      - run: echo "DIFF::use=$(ls vendor | tr '\\n' ' ')"
  look:
''' + T + '''    steps:
      - uses: actions/cache/restore@v4
        id: k
        with: {path: nothing, key: mt-dl-never, restore-keys: mt-dl-v1-}
      - run: echo "DIFF::look=${{ steps.k.outputs.cache-matched-key }}"
'''
FETCH = ('x', '#!/bin/bash\n# fetches what is missing, as a package manager does\nmkdir -p vendor meta\nwhile read -r n v; do [ -e "vendor/$n" ] || echo "$v" > "vendor/$n"; done < deps.txt\ncp deps.txt meta/list\n')
FETCH2 = ('x', FETCH[1].replace('[ -e "vendor/$n" ] || ', ''))
VERIFY = ('x', '#!/bin/bash\nwhile read -r n v; do [ "$(cat "vendor/$n")" = "$v" ] || { echo "$n: want $v"; exit 5; }; done < deps.txt\ncmp deps.txt meta/list\n')
fx('cache', [],
   ('good', {'.github/workflows/cache.yml': CACHE_WF, '.gitignore': 'vendor/\nmeta/\n', 'deps.txt': 'a 1\nb 1\n', 'fetch.sh': FETCH, 'verify.sh': VERIFY}),
   ('same-deps', {'README': 'text\n'}),
   ('dep-change-stale', {'deps.txt': 'a 1\nb 2\n'}),
   ('fix-fetch', {'fetch.sh': FETCH2}),
   ('revert-deps', {'deps.txt': 'a 1\nb 1\n'}),
   ('add-dep', {'deps.txt': 'a 1\nb 1\nc 3\n'}))

# 12 Build output shared with needs, ignored files, git state, step order
MISC_WF = '''name: misc
on: push
defaults: {run: {shell: bash}}
jobs:
  build:
''' + T + '''    steps:
''' + CO + '''      - run: mkdir -p build && sed s/@V@/$(cat ver)/ app.in > build/app.sh
      - run: echo "DIFF::fresh=$(ls build | wc -l)"
  test:
    needs: build
''' + T + '''    steps:
''' + CO + '''      - run: |
          test -e build/app.sh && echo "DIFF::leak=yes" || echo "DIFF::leak=no"
          mkdir -p build && sed s/@V@/$(cat ver)/ app.in > build/app.sh
      - run: bash build/app.sh | tee result.txt; grep -q "^v[0-9]" result.txt
      - run: ./tools/check result.txt
  tree:
''' + T + '''    steps:
''' + CO + '''      - run: echo "DIFF::files=$(git ls-files | grep -v '^.github\\|gitattributes' | tr '\\n' ' ')"
      - run: test -z "$(git status --porcelain)"; test -L link; cat link
'''
fx('misc', [{'job': 'misc.yml/build', 'inputs': ['app.in', 'ver']}, {'job': 'misc.yml/test', 'inputs': ['app.in', 'ver', 'tools/**']}],
   ('good', {'.github/workflows/misc.yml': MISC_WF, '.gitignore': 'build/\nresult.txt\n', 'ver': '1\n', 'app.in': 'echo "v@V@"\n',
             'tools/check': ('x', '#!/bin/sh\ngrep -q v "$1"\n'), 'link': ('l', 'ver')}),
   ('bug', {'app.in': 'echo "V@V@"\n'}),
   ('fix', {'app.in': 'echo "v@V@"\n'}),
   ('mode-only', {'tools/check': '#!/bin/sh\ngrep -q v "$1"\n'}),
   ('link', {'tools/check': ('x', '#!/bin/sh\ngrep -q v "$1"\n'), 'ver': None, 'version': '1\n', 'app.in': 'echo "v1"\n'}))

KEYS = {
    'isolate': {'isolate': True}, 'hosted': {'hosted': True}, 'parallel': {'parallel': 4, 'isolate': True}, 'headroom': {'parallel': 3, 'memory_headroom': 500, 'isolate': True},
    'npmci': {'reuse': ['npm-ci']}, 'npmci-iso': {'reuse': ['npm-ci'], 'isolate': True}, 'snap': {'reuse': ['npm-ci-snapshot'], 'isolate': True},
    'dup': {'reuse': ['duplicate-legs']}, 'dup-iso': {'reuse': ['duplicate-legs'], 'isolate': True}, 'persist': {'actions_cache': 'persist'},
    'persist-iso': {'actions_cache': 'persist', 'isolate': True}, 'tc': {'task_cache': True}, 'tc-iso': {'task_cache': True, 'isolate': True},
    'local': {'toolchains': 'local'}, 'remote': {'remote_actions': True}, 'strict': {'os_policy': 'strict'}, 'osall': {'os_policy': 'all'}, 'none': {},
}


def variants(seed, n):
    """n random pairs of single-key configs (merged; lists are joined)."""
    r, out, names = random.Random(seed), [], sorted(KEYS)
    while len(out) < n:
        a, b = r.sample(names, 2)
        c = {}
        for k in (a, b):
            for x, v in KEYS[k].items():
                c[x] = c[x] + v if x in c and isinstance(v, list) else v
        if a + '+' + b not in [o[0] for o in out]:
            out.append((a + '+' + b, c))
    return out


def tree(name, i):
    """{path: (mode, text)} of state i (1-based)."""
    t = {}
    for _, patch in FX[name]['states'][:i]:
        for p, v in patch.items():
            if v is None:
                t.pop(p, None)
            else:
                t[p] = v if isinstance(v, tuple) else ('', v)
    return t


def write(root, name, i):
    for p, (mode, text) in tree(name, i).items():
        f = os.path.join(root, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        if mode == 'l':
            if not os.path.islink(f):
                os.symlink(text, f)
            continue
        open(f, 'w').write(text)
        os.chmod(f, 0o755 if mode == 'x' else 0o644)


if __name__ == '__main__':
    for n in FX:
        write(os.path.join(ROOT, 'fixtures', 'mt-h-' + n), n, 1)
        print('mt-h-' + n, [s[0] for s in FX[n]['states']])
