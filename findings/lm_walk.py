#!/usr/bin/env python3
"""LM: random walks over commits: cached lci runs in one clone against a clean oracle (Linux only).

A walk has a project (small, real toolchain), a configuration (.lci.yml) and a seeded list of edits. After the edits of a step lci runs
in the same clone with the caches of the walk; the oracle is a new clone of the same state with a new HOME, TMPDIR and lci state and
`lci run --isolate --no-cache`. Compared: job and leg status, reason, the step results of legs that ran, DIFF:: markers, job outputs seen by
later jobs (as markers), exit code, `lci status --local` ready. A new difference is reduced (drop edits as long as it stays) and
probed: which part of the state must be thrown away before the last run to lose it (leg/task cache, slots, HOME, ignored files, persisted cache).

  lm_walk.py walk <project,..|all> <config,..|all> <first seed> <seconds> [steps]     results go to $LM_ROOT/res/<seed>.json
  lm_walk.py replay <project> <config> '<json ops>' [-v]
  lm_walk.py reduce <seed> [n]                         reduce and probe the n-th difference of a walk
  lm_walk.py sum                                       table of all results
Environment: LM_ROOT (an empty folder of its own, required), LCI (binary), LM_PATH (folders put in front of PATH), LM_MAXMB (default 1200).
"""
import collections, hashlib, json, os, random, re, shutil, signal, subprocess, sys, time
ROOT = os.path.realpath(os.environ['LM_ROOT']); LCI = os.environ.get('LCI', 'lci'); MAXMB = int(os.environ.get('LM_MAXMB', '1200'))
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^AI_AGENT$|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_|^LCI|^LM_', re.I)
CO = '      - uses: actions/checkout@v5\n'
def J(name, steps, head='', co=CO): return f'  {name}:\n{head}    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n{co}{steps}'
def run(c, ind=6): return ' ' * ind + '- run: |\n' + ''.join(' ' * (ind + 4) + l + '\n' for l in c.strip('\n').split('\n'))
UP = lambda n, p: f'      - uses: actions/upload-artifact@v4\n        with: {{name: {n}, path: "{p}"}}\n'
DOWN = lambda n, p: f'      - uses: actions/download-artifact@v4\n        with: {{name: {n}, path: "{p}"}}\n'
ALWAYS = '    if: always()\n'

# ---------------------------------------------------------------- projects: files, variants of files (index 0 is the good start), declared task inputs
P = {}
P['c'] = dict(
  ci='on: push\njobs:\n'
   + J('make', run('make -s test VERSION="$(cat VERSION)"') + UP('app', 'build/app') )
   + J('plain', run('make -s test'))
   + J('gen', run('make -s src/table.inc\nmake -s build/app\n./build/app table\ngit status --porcelain | sed "s/^/DIFF::st=/"'))
   + J('cmk', run('cmake -S . -B out -DCMAKE_BUILD_TYPE=Debug > /dev/null\ncmake --build out > /dev/null\n./out/app all'))
   + J('inc', '      - uses: actions/cache@v4\n        with:\n          path: build\n          key: o-${{ hashFiles(\'src/**\', \'include/**\', \'Makefile\') }}\n          restore-keys: o-\n' + run('make -s test'))
   + J('ship', DOWN('app', 'dl') + run('chmod +x dl/app\n./dl/app all\n./dl/app version | grep -x "DIFF::version=$(cat VERSION)"'), '    needs: make\n'),
  files={'Makefile': ['CFLAGS = -Iinclude -DVERSION=\'"$(VERSION)"\'\nVERSION ?= dev\nOBJ = build/calc.o build/table.o build/main.o\ntest: build/app\n\t./build/app all\nbuild/app: $(OBJ)\n\tcc -o $@ $(OBJ)\nbuild/%.o: src/%.c Makefile\n\t@mkdir -p build\n\tcc $(CFLAGS) -MMD -c -o $@ $<\nsrc/table.inc: gen/table.txt\n\tsed "s/.*/&,/" $< > $@\nbuild/table.o: src/table.inc\n-include $(OBJ:.o=.d)\n',
                      'CFLAGS = -Iinclude -O1 -DVERSION=\'"$(VERSION)"\'\nVERSION ?= dev\nOBJ = build/calc.o build/table.o build/main.o\ntest: build/app\n\t./build/app all\nbuild/app: $(OBJ)\n\tcc -o $@ $(OBJ)\nbuild/%.o: src/%.c\n\t@mkdir -p build\n\tcc $(CFLAGS) -MMD -c -o $@ $<\nsrc/table.inc: gen/table.txt\n\tsed "s/.*/&,/" $< > $@\nbuild/table.o: src/table.inc\n-include $(OBJ:.o=.d)\n'],
   'CMakeLists.txt': ['cmake_minimum_required(VERSION 3.16)\nproject(app C)\nadd_compile_definitions(VERSION="cm")\nadd_executable(app src/main.c src/calc.c src/table.c)\ntarget_include_directories(app PRIVATE include)\n'],
   'include/calc.h': ['int add(int a, int b);\n#define SCALE 2\n', 'int add(int a, int b);\n#define SCALE 3\n', 'int add(int a, int b);\n#define SCALE 2 /* note */\n', 'int add(int a);\n#define SCALE 2\n'],
   'include/table.h': ['extern int table[]; extern int ntable;\n'],
   'src/calc.c': ['#include "calc.h"\nint add(int a, int b) { return a + b; }\n', '#include "calc.h"\nint add(int a, int b) { return a - b; }\n', '#include "calc.h"\nint add(int a, int b) { return b + a; }\n', '#include "calc.h"\nint add(int a, int b) { return a + b }\n'],
   'src/table.c': ['#include "table.h"\nint table[] = {\n#include "table.inc"\n};\nint ntable = sizeof table / sizeof table[0];\n'],
   'src/table.inc': ['1,\n2,\n', '1,\n2,\n3,\n', '1,\n7,\n'], 'gen/table.txt': ['1\n2\n', '1\n2\n3\n', '1\n7\n'],
   'src/main.c': ['#include <stdio.h>\n#include <string.h>\n#include "calc.h"\n#include "table.h"\nint main(int c, char **v) {\n  if (c > 1 && !strcmp(v[1], "version")) { printf("DIFF::version=%s\\n", VERSION); return 0; }\n  int s = 0; for (int i = 0; i < ntable; i++) s += table[i];\n  printf("DIFF::app=%d %d %d\\n", add(2, 1), SCALE, s);\n  return add(2, 1) != 3 || SCALE != 2 || s > 9;\n}\n'],
   'VERSION': ['1.0\n', '1.1\n']},
  ign='build/\nout/\ndl/\n*.o\n', ignored=['build/junk.o', 'out/x.txt'], inputs=['Makefile', 'CMakeLists.txt', 'src/**', 'include/**', 'gen/**', 'VERSION'])

GOCALC = 'package calc\n\nimport _ "embed"\n\n//go:embed data.txt\nvar Data string\n\nfunc Add(a, b int) int { return a %s b }\n'
P['go'] = dict(
  ci='on: push\njobs:\n'
   + J('list', '      - id: l\n        run: echo "pk=$(go list ./... | sed \'s,.*/,,\' | grep -v "^app$" | python3 -c \'import sys, json; print(json.dumps(sys.stdin.read().split()))\')" >> "$GITHUB_OUTPUT"\n', '    outputs: {pk: "${{ steps.l.outputs.pk }}"}\n')
   + J('test', run('go test ./internal/${{ matrix.p }}'), '    needs: list\n    strategy:\n      fail-fast: false\n      matrix: {p: "${{ fromJSON(needs.list.outputs.pk) }}"}\n')
   + J('all', '      - uses: actions/setup-go@v6\n        with: {go-version-file: go.mod, cache: false}\n' + run('go vet ./...\ngo test -count=1 ./...'))
   + J('build', run('CGO_ENABLED=0 go build -trimpath -ldflags "-X main.version=$(cat VERSION)" -o bin/app .\n./bin/app | sed "s/^/DIFF::app=/"') + UP('app', 'bin/app'))
   + J('e2e', DOWN('app', 'dl') + run('chmod +x dl/app\n./dl/app | sed "s/^/DIFF::e2e=/"\n./dl/app | grep -q "^$(cat VERSION) 3$"'), '    needs: [build, test]\n'),
  files={'go.mod': ['module example.com/app\n\ngo 1.21\n', 'module example.com/app\n\ngo 1.22\n', 'module example.com/app\n\ngo 1.99\n'],
   'main.go': ['package main\n\nimport (\n\t"fmt"\n\n\t"example.com/app/internal/calc"\n)\n\nvar version = "dev"\n\nfunc main() { fmt.Println(version, calc.Add(1, 2)) }\n'],
   'internal/calc/calc.go': [GOCALC % '+', GOCALC % '-', '// Doc.\n' + GOCALC % '+', GOCALC % '+ +'],
   'internal/calc/data.txt': ['one\n', 'two\n', 'bad\n'],
   'internal/calc/calc_test.go': ['package calc\n\nimport (\n\t"os"\n\t"strings"\n\t"testing"\n)\n\nfunc TestAdd(t *testing.T) {\n\tif Add(1, 2) != 3 {\n\t\tt.Fatal("add")\n\t}\n\tif strings.Contains(Data, "bad") {\n\t\tt.Fatal(Data)\n\t}\n}\n\nfunc TestFile(t *testing.T) {\n\tb, err := os.ReadFile("testdata/in.txt")\n\tif err != nil || string(b) == "bad\\n" {\n\t\tt.Fatal(string(b), err)\n\t}\n}\n'],
   'internal/calc/testdata/in.txt': ['a\n', 'b\n', 'bad\n'],
   'internal/text/text.go': ['package text\n\nfunc Up(s string) string { return s + "!" }\n', 'package text\n\nfunc Up(s string) string { return s }\n'],
   'internal/text/text_test.go': ['package text\n\nimport "testing"\n\nfunc TestUp(t *testing.T) {\n\tif Up("a") != "a!" {\n\t\tt.Fatal()\n\t}\n}\n', 'package text\n\nimport "testing"\n\nfunc TestUp(t *testing.T) { t.Skip() }\n'],
   'VERSION': ['1.0\n', '1.1\n']},
  ign='bin/\ndl/\n*.test\n', ignored=['bin/app', 'x.test'], inputs=['go.mod', '**/*.go', 'internal/**', 'VERSION'])

def npmfiles():
    pk = lambda n, d, x='': f'{{"name":"@w/{n}","version":"1.0.0","main":"index.js"{x},"dependencies":{{{d}}}}}\n'
    l = json.loads(LOCK)
    def lock(v, i, cli=True):
        q = json.loads(LOCK); q['packages']['node_modules/ms'].update(version=v, resolved=f'https://registry.npmjs.org/ms/-/ms-{v}.tgz', integrity=i); q['packages']['packages/core']['dependencies']['ms'] = v
        return json.dumps(q, indent=2) + '\n'
    return {'package.json': ['{"name":"root","private":true,"workspaces":["packages/*"]}\n', '{"name":"root","private":true,"workspaces":["packages/*"],"scripts":{"x":"echo"}}\n'],
     'package-lock.json': [lock('2.1.3', I213), lock('2.0.0', I200)], '.npmrc': ['fund=false\naudit=false\n', 'fund=false\naudit=false\nomit=dev\n'],
     'packages/core/package.json': [pk('core', '"ms":"2.1.3"'), pk('core', '"ms":"2.0.0"'), pk('core', '"ms":"2.1.3"').replace('1.0.0', '1.2.0')], 'packages/cli/package.json': [pk('cli', '"@w/core":"1.0.0"', ',"bin":{"wcli":"bin.js"}'), pk('cli', '"@w/core":"1.0.0"', ',"bin":{"wcli":"bin2.js"}')],
     'packages/core/index.js': ["const ms = require('ms')\nexports.t = s => ms(s) + 1\n", "const ms = require('ms')\nexports.t = s => ms(s) + 2\n", "exports.t = s => 60001\n"],
     'packages/core/test.js': ["const t = require('node:test'), a = require('node:assert')\nt('t', () => a.equal(require('./index.js').t('1m'), 60001))\nconsole.log('DIFF::ms=' + require('ms/package.json').version)\n"],
     'packages/cli/index.js': ["module.exports = require('@w/core').t\n"], 'packages/cli/bin.js': ["#!/usr/bin/env node\nconsole.log('DIFF::cli=' + require('./index.js')('1s'))\n", "#!/usr/bin/env node\nconsole.log('DIFF::cli=x' + require('./index.js')('1s'))\n"],
     'packages/cli/test.js': ["const t = require('node:test'), a = require('node:assert')\nt('c', () => a.equal(require('./index.js')('1s'), 1001))\n"],
     'src/a.ts': ['export const a: number = 1\n', 'export const a: number = 2\n', 'export const a: number = "x"\n'], 'src/b.ts': ['import { a } from "./a"\nconsole.log("DIFF::ts=" + (a + 1))\nif (a > 1) throw new Error("a")\n', 'import { a } from "./a"\nconsole.log("DIFF::ts=" + a)\n'],
     'tsconfig.json': ['{"compilerOptions":{"rootDir":"src","types":[],"outDir":"dist","module":"commonjs","strict":true,"incremental":true,"tsBuildInfoFile":"dist/.info","noEmitOnError":true},"include":["src"]}\n', '{"compilerOptions":{"rootDir":"src","types":[],"outDir":"dist","module":"commonjs","strict":false,"incremental":true,"tsBuildInfoFile":"dist/.info","noEmitOnError":true},"include":["src"]}\n'],
     '.github/actions/ver/action.yml': ['inputs: {f: {default: package.json}}\noutputs: {v: {}}\nruns: {using: node24, main: main.js}\n', 'inputs: {f: {default: packages/core/package.json}}\noutputs: {v: {}}\nruns: {using: node24, main: main.js}\n'],
     '.github/actions/ver/main.js': ["const fs = require('fs'); const p = JSON.parse(fs.readFileSync(process.env.INPUT_F)); fs.appendFileSync(process.env.GITHUB_OUTPUT, 'v=' + p.name + (p.version || '') + '\\n')\n", "const fs = require('fs'); fs.appendFileSync(process.env.GITHUB_OUTPUT, 'v=const\\n')\n"]}
LOCK = json.dumps({"name": "root", "lockfileVersion": 3, "requires": True, "packages": {"": {"name": "root", "workspaces": ["packages/*"]}, "node_modules/@w/cli": {"resolved": "packages/cli", "link": True}, "node_modules/@w/core": {"resolved": "packages/core", "link": True},
  "node_modules/ms": {"version": "", "license": "MIT"}, "packages/cli": {"name": "@w/cli", "version": "1.0.0", "dependencies": {"@w/core": "1.0.0"}, "bin": {"wcli": "bin.js"}}, "packages/core": {"name": "@w/core", "version": "1.0.0", "dependencies": {"ms": ""}}}})
I213 = 'sha512-6FlzubTLZG3J2a/NVCAleEhjzq5oxgHyaCU9yYXvcLsvoVaHJq/s5xXI6/XXP6tz7R9xAOtHnSO/tXtF3WRTlA=='
I200 = 'sha512-Tpp60P6IUJDTuOq/5Z8cdskzJujfwqfOTkrwIwj7IRISpnkJnT6SyJ4PCPnGMoFjC9ddhal5KVIYtAt97ix05A=='
P['node'] = dict(
  ci='on: push\njobs:\n'
   + J('plan', '      - id: p\n        run: echo "pk=$(cd packages && ls -d */ | tr -d / | node -p \'JSON.stringify(fs.readFileSync(0, "utf8").trim().split("\\n"))\')" >> "$GITHUB_OUTPUT"\n      - id: v\n        uses: ./.github/actions/ver\n', '    outputs: {pk: "${{ steps.p.outputs.pk }}", v: "${{ steps.v.outputs.v }}"}\n')
   + J('test', run('npm ci') + '      - run: node --test\n        working-directory: packages/${{ matrix.p }}\n', '    needs: plan\n    strategy:\n      fail-fast: false\n      matrix: {p: "${{ fromJSON(needs.plan.outputs.pk) }}"}\n')
   + J('bin', run('npm ci') + run('npx --no-install wcli\nnode -p \'"DIFF::ms=" + require("ms/package.json").version\'\nls node_modules/.bin | sed "s/^/DIFF::bin:/;s/$/=1/"'))
   + J('ts', run('tsc -p .\nnode dist/b.js\nls dist | sed "s/^/DIFF::d:/;s/$/=1/"') + UP('dist', 'dist'))
   + J('use', DOWN('dist', 'dl') + run('npm ci') + run('node dl/b.js\necho "DIFF::v=${{ needs.plan.outputs.v }}"'), '    needs: [ts, plan]\n'),
  files=npmfiles(), modes=['packages/cli/bin.js'], ign='node_modules/\ndist/\ndl/\n', ignored=['node_modules/ms/index.js', 'dist/b.js', 'dist/zz.js', 'node_modules/.cache/x'], inputs=['package*.json', '.npmrc', 'packages/**', 'src/**', 'tsconfig.json'])

P['py'] = dict(
  ci='on: push\njobs:\n'
   + J('test', '      - uses: actions/setup-python@v6\n        with: {python-version: "${{ matrix.v }}"}\n' + run('pip install -q -r requirements.txt\npython -m unittest -q\npython -c "import six; print(\'DIFF::six=\' + six.__version__)"'), '    strategy:\n      fail-fast: false\n      matrix: {v: ["3.x", "3"]}\n')
   + J('venv', run('python3 -m venv --without-pip .venv\npython3 -m pip -q --python .venv/bin/python install -r requirements.txt\n.venv/bin/python -m unittest -q\npython3 -m pip --python .venv/bin/python list --format=freeze | grep -v "^pip" | sed "s/==/=/;s/^/DIFF::/"'))
   + J('gen', run('python3 tools/gen.py --check\npython3 -c "import src.schema as s; print(\'DIFF::schema=%s\' % s.F)"'))
   + J('db', run('python3 tools/migrate.py data/app.db\npython3 tools/migrate.py data/app.db') + UP('db', 'data/app.db'))
   + J('q', DOWN('db', 'dl') + run('python3 -c "import sqlite3; print(\'DIFF::cols=%s\' % [r[1] for r in sqlite3.connect(\'dl/app.db\').execute(\'pragma table_info(t)\')])"'), '    needs: db\n'),
  files={'requirements.txt': ['six==1.17.0\n', 'six==1.16.0\n', '# none\n'], 'src/__init__.py': [''], 'src/schema.py': ['F = ["a", "b"]\n', 'F = ["a", "b", "c"]\n'], 'schema.txt': ['a\nb\n', 'a\nb\nc\n'],
   'src/app.py': ['import six\ndef f(x): return six.text_type(x) + "1"\n', 'import six\ndef f(x): return six.text_type(x) + "2"\n', 'def f(x): return str(x) + "1"\n'],
   'tests/__init__.py': [''], 'tests/test_app.py': ['import unittest\nfrom src.app import f\nclass T(unittest.TestCase):\n    def test_f(self): self.assertEqual(f(1), "11")\n'], 'tests/test_b.py': ['import unittest, json, os\nclass T(unittest.TestCase):\n    def test_d(self): self.assertEqual(json.load(open(os.path.join(os.path.dirname(__file__), "d.json")))["n"], 1)\n'], 'tests/d.json': ['{"n": 1}\n', '{"n": 2}\n', '{"n":  1}\n'],
   'tools/gen.py': ['import sys\nw = "F = [%s]\\n" % ", ".join(\'"%s"\' % l for l in open("schema.txt").read().split())\nif "--check" in sys.argv: sys.exit(open("src/schema.py").read() != w)\nopen("src/schema.py", "w").write(w)\n'],
   'tools/migrate.py': ['import sqlite3, sys, os, glob\nos.makedirs(os.path.dirname(sys.argv[1]), exist_ok=True)\nd = sqlite3.connect(sys.argv[1]); d.execute("create table if not exists done(n)")\nfor f in sorted(glob.glob("migrations/*.sql")):\n    if not d.execute("select 1 from done where n=?", (f,)).fetchone(): d.executescript(open(f).read()); d.execute("insert into done values (?)", (f,)); d.commit()\n'],
   'migrations/001.sql': ['create table t(a);\n', 'create table t(a, z);\n'], 'migrations/002.sql': ['alter table t add column b;\n', 'alter table t add column c;\n', 'alter table t add b\n);']},
  ign='__pycache__/\n.venv/\ndata/\ndl/\n', ignored=['data/app.db', 'data/x', 'src/__pycache__/old.pyc'], inputs=['requirements.txt', 'src/**', 'tests/**', 'schema.txt', 'tools/**', 'migrations/**'])

P['rust'] = dict(
  ci='on: push\nenv: {CARGO_TERM_COLOR: never, CARGO_INCREMENTAL: "0"}\njobs:\n'
   + J('test', run('cargo test -q --workspace --offline'))
   + J('inc', '      - uses: actions/cache@v4\n        with:\n          path: target\n          key: t-${{ hashFiles(\'**/*.rs\', \'Cargo.lock\') }}\n          restore-keys: t-\n' + run('cargo run -q --offline -p app | sed "s/^/DIFF::inc=/"\ncargo run -q --offline -p app | grep -q "^3 "'))
   + J('build', run('cargo build -q --offline -p app\n./target/debug/app | sed "s/^/DIFF::app=/"') + UP('app', 'target/debug/app'))
   + J('e2e', DOWN('app', 'dl') + run('chmod +x dl/app\n./dl/app | sed "s/^/DIFF::e2e=/"\n./dl/app | grep -q "^3 "'), '    needs: build\n'),
  files={'Cargo.toml': ['[workspace]\nmembers = ["app", "lib"]\nresolver = "2"\n', '[workspace]\nmembers = ["app", "lib"]\nresolver = "2"\n[profile.dev]\noverflow-checks = false\n'], 'Cargo.lock': ['# This file is automatically @generated by Cargo.\n# It is not intended for manual editing.\nversion = 4\n\n[[package]]\nname = "app"\nversion = "0.1.0"\ndependencies = [\n "lib",\n]\n\n[[package]]\nname = "lib"\nversion = "0.1.0"\n'],
   'app/Cargo.toml': ['[package]\nname = "app"\nversion = "0.1.0"\nedition = "2021"\n[dependencies]\nlib = { path = "../lib" }\n', '[package]\nname = "app"\nversion = "0.1.0"\nedition = "2021"\n[dependencies]\nlib = { path = "../lib", features = ["neg"] }\n'], 'lib/Cargo.toml': ['[package]\nname = "lib"\nversion = "0.1.0"\nedition = "2021"\n[features]\nneg = []\n'],
   'app/build.rs': ['fn main() { println!("cargo:rerun-if-changed=msg.txt"); let m = std::fs::read_to_string("msg.txt").unwrap(); println!("cargo:rustc-env=MSG={}", m.trim()); }\n'], 'app/msg.txt': ['hi\n', 'ho\n'],
   'app/src/main.rs': ['fn main() { println!("{} {}", lib::add(1, 2), env!("MSG")); }\n'], 'lib/src/lib.rs': ['pub fn add(a: i32, b: i32) -> i32 { if cfg!(feature = "neg") { a - b } else { a + b } }\n#[test]\nfn t() { assert_eq!(add(1, 2), 3); assert_ne!(include_str!("d.txt"), "bad\\n"); }\n', 'pub fn add(a: i32, b: i32) -> i32 { a - b }\n#[test]\nfn t() { assert_eq!(add(1, 2), 3); assert_ne!(include_str!("d.txt"), "bad\\n"); }\n', 'pub fn add(a: i32, b: i32) -> i32 { b + a }\n#[test]\nfn t() { assert_eq!(add(1, 2), 3); assert_ne!(include_str!("d.txt"), "bad\\n"); }\n'], 'lib/src/d.txt': ['ok\n', 'bad\n', 'o2\n']},
  ign='target/\ndl/\n', ignored=['target/x'], inputs=['Cargo.*', 'app/**', 'lib/**'])

P['java'] = dict(
  ci='on: push\njobs:\n'
   + J('test', run('mkdir -p out\njavac -d out $(find src test -name "*.java")\njava -cp out:res test.Main'))
   + J('ant', '      - uses: actions/setup-java@v5\n        with: {distribution: temurin, java-version: 21}\n' + run('sh build.sh\njava -cp classes:res app.Main'))
   + J('jar', run('mkdir -p out\njavac -d out $(find src -name "*.java")\njar --create --file app.jar --main-class app.Main -C out . -C res .\njava -jar app.jar') + UP('jar', 'app.jar'))
   + J('run', DOWN('jar', 'dl') + run('java -jar dl/app.jar'), '    needs: jar\n'),
  files={'src/app/Main.java': ['package app;\npublic class Main { public static void main(String[] a) throws Exception { var in = Main.class.getResourceAsStream("/m.txt"); System.out.println("DIFF::m=" + new String(in.readAllBytes()).trim() + " " + Calc.add(1, 2) + " " + K.N); if (Calc.add(1, 2) != 3) System.exit(3); } }\n'], 'src/app/Calc.java': ['package app;\npublic class Calc { public static int add(int a, int b) { return a + b; } }\n', 'package app;\npublic class Calc { public static int add(int a, int b) { return a - b; } }\n', 'package app;\npublic class Calc { public static long add(int a, int b) { return a + b; } }\n'],
   'src/app/K.java': ['package app;\nclass K { static final int N = 1; }\n', 'package app;\nclass K { static final int N = 2; }\n'], 'test/Main.java': ['package test;\npublic class Main { public static void main(String[] a) { System.out.println("DIFF::t=" + app.Calc.add(2, 2)); if (app.Calc.add(2, 2) != 4) throw new AssertionError(); } }\n'], 'res/m.txt': ['one\n', 'two\n'],
   'build.sh': ['set -e\nmkdir -p classes\nfor f in src/app/*.java; do c=classes/app/$(basename $f .java).class; if [ ! -f $c ] || [ $f -nt $c ]; then javac -cp classes -sourcepath src -d classes $f; fi; done\n']},
  ign='out/\nclasses/\ndl/\n*.jar\n', ignored=['out/x', 'classes/y'], inputs=['src/**', 'test/**', 'res/**', 'build.sh'])

SHCI = 'name: CI\non:\n  push:\n  pull_request:\n  workflow_dispatch:\n    inputs: {level: {type: choice, options: [low, high], default: low}}\nenv: {WF: w1}\njobs:\n' \
   + J('plan', '      - id: p\n        run: |\n          echo "pk=[$(ls pkg | sed \'s/.*/"&"/\' | paste -sd,)]" >> "$GITHUB_OUTPUT"\n          echo "ver=$(cat VERSION)" >> "$GITHUB_OUTPUT"\n', '    outputs: {pk: "${{ steps.p.outputs.pk }}", ver: "${{ steps.p.outputs.ver }}"}\n') \
   + J('test', run('bash scripts/test.sh ${{ matrix.p }}'), '    needs: plan\n    strategy:\n      fail-fast: false\n      matrix: {p: "${{ fromJSON(needs.plan.outputs.pk) }}"}\n') \
   + J('act', '      - id: g\n        uses: ./.github/actions/greet\n        with: {who: "${{ github.ref_name }}"}\n      - id: j\n        uses: ./.github/actions/js\n' + run('echo "DIFF::act=${{ steps.g.outputs.t }} ${{ steps.j.outputs.v }}"')) \
   + '  lib:\n    needs: plan\n    uses: ./.github/workflows/lib.yml\n    with: {v: "${{ needs.plan.outputs.ver }}"}\n' \
   + J('make', run('mkdir -p dist\ncat pkg/*/a.txt > dist/all.txt') + UP('dist', 'dist')) \
   + J('check', DOWN('dist', 'dl') + run('cat pkg/*/a.txt | cmp - dl/all.txt\n! grep BAD dl/all.txt\necho "DIFF::sum=$(sha256sum < dl/all.txt | cut -c1-8) $E $WF"'), '    needs: [make, plan]\n') \
   + J('tree', run('python3 scripts/tree.py')) \
   + J('dep', '      - id: c\n        uses: actions/cache@v4\n        with:\n          path: .cache/dep\n          key: dep-${{ hashFiles(\'pkg/*/lock.txt\') }}\n      - if: steps.c.outputs.cache-hit != \'true\'\n        run: mkdir -p .cache/dep && cat pkg/*/lock.txt > .cache/dep/all\n' + run('cat pkg/*/lock.txt | cmp - .cache/dep/all\nsed "s/^/DIFF::dep:/;s/$/=1/" .cache/dep/all\n! grep BAD .cache/dep/all')) \
   + J('ctx', run('echo "DIFF::ref=${{ github.ref }} ${{ github.event_name }} ${{ github.sha }} ${{ github.repository }}"\necho "DIFF::ev=${{ github.event.before }} ${{ github.event.created }} ${{ github.event.forced }} ${{ join(github.event.commits.*.message, \'|\') }}"\necho "DIFF::in=${{ inputs.level }} ${{ vars.V }} $E ${{ secrets.S == \'zq-one\' }} ${{ hashFiles(\'pkg/*/*.txt\') }}"\necho "DIFF::desc=$(git describe --tags --always) $(git log --format=%s | wc -l)"'), co='      - uses: actions/checkout@v5\n        with: {fetch-depth: 0}\n') \
   + J('mod', run('echo "DIFF::sub=$(cat sub/f.txt)"\n! grep BAD sub/f.txt'), co='      - uses: actions/checkout@v5\n        with: {submodules: true}\n') \
   + J('soft', run('bash scripts/test.sh b'), '    continue-on-error: true\n') \
   + J('gate', run('echo "DIFF::gate=${{ join(needs.*.result, \',\') }} ${{ needs.lib.outputs.r }}"') + '      - if: contains(needs.*.result, \'failure\')\n        run: exit 1\n', '    needs: [plan, test, act, lib, make, check, tree, dep, mod, soft]\n' + ALWAYS, co='')
P['sh'] = dict(ci=SHCI, sub=True,
  files={'.github/workflows/lib.yml': ['on: {workflow_call: {inputs: {v: {type: string}}, outputs: {r: {value: "${{ jobs.one.outputs.r }}"}}}}\njobs:\n  one:\n    outputs: {r: "${{ steps.s.outputs.r }}"}\n    runs-on: ubuntu-latest\n    steps:\n' + CO + '      - id: s\n        run: echo "r=$(cat VERSION)-${{ inputs.v }}-ONE" >> "$GITHUB_OUTPUT"; echo "DIFF::lib=${{ inputs.v }}"\n'],
    '.github/workflows/pk.yml': ['on: {push: {paths: ["pkg/a/**"]}}\njobs:\n' + J('only', run('bash scripts/test.sh a')), 'on: {push: {paths: ["pkg/b/**"]}}\njobs:\n' + J('only', run('bash scripts/test.sh b'))],
    '.github/actions/greet/action.yml': ['inputs: {who: {default: x}}\noutputs: {t: {value: "${{ steps.t.outputs.t }}"}}\nruns:\n  using: composite\n  steps:\n    - {id: t, shell: bash, run: \'echo "t=ONE $("$GITHUB_ACTION_PATH/say.sh") ${{ inputs.who }}" >> $GITHUB_OUTPUT\'}\n', 'inputs: {who: {default: x}}\noutputs: {t: {value: "${{ steps.t.outputs.t }}"}}\nruns:\n  using: composite\n  steps:\n    - {id: t, shell: bash, run: \'echo "t=TWO $("$GITHUB_ACTION_PATH/say.sh") ${{ inputs.who }}" >> $GITHUB_OUTPUT\'}\n'],
    '.github/actions/greet/say.sh': ['#!/bin/sh\necho s1\n', '#!/bin/sh\necho s2\n', '#!/bin/sh\nexit 3\n'], '.github/actions/js/action.yml': ['outputs: {v: {}}\nruns: {using: node24, main: m.js}\n'], '.github/actions/js/m.js': ["require('fs').appendFileSync(process.env.GITHUB_OUTPUT, 'v=' + require('./d.json').v + '\\n')\n"], '.github/actions/js/d.json': ['{"v": 1}\n', '{"v": 2}\n', '{"v": }\n'],
    'scripts/test.sh': ['set -e\ncd pkg/$1\necho "DIFF::t=$1 $(cat a.txt) $(cat lock.txt)"\n! grep BAD a.txt\nif [ -f run.sh ]; then ./run.sh; fi\n', 'set -e\ncd pkg/$1\necho "DIFF::t2=$1 $(cat a.txt)"\n! grep BAD a.txt\nif [ -f run.sh ]; then ./run.sh; fi\n'],
    'scripts/tree.py': ['import hashlib, os, subprocess\nfor f in sorted(os.fsdecode(x) for x in subprocess.run(["git", "ls-files", "-z"], capture_output=True).stdout.split(b"\\0") if x):\n    if f.startswith(".lci"): continue\n    d = "L" + os.readlink(f) if os.path.islink(f) else "dir" if os.path.isdir(f) else "none" if not os.path.exists(f) else "%d%s" % (os.access(f, os.X_OK) and os.stat(f).st_mode & 0o100 > 0, hashlib.md5(open(f, "rb").read()).hexdigest()[:6])\n    print("DIFF::T:%s=%s" % (ascii(f), d))\nst = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.split("\\n")\nprint("DIFF::st=%s" % [l for l in st if l])\n'],
    'pkg/a/a.txt': ['a1\n', 'a2\n', 'BAD\n', 'a1\r\n'], 'pkg/b/a.txt': ['b1\n', 'b2\n', 'BAD\n'], 'pkg/a/lock.txt': ['la 1\n', 'la 2\n', 'BAD\n'], 'pkg/b/lock.txt': ['lb 1\n', 'lb 2\n'], 'pkg/a/run.sh': ['#!/bin/sh\necho DIFF::run=1\n', '#!/bin/sh\necho DIFF::run=2\n', '#!/bin/bash\necho DIFF::run=$0\n'],
    'VERSION': ['1.0\n', '1.1\n'], 'README.md': ['r\n', 'r2\n'], '.gitattributes': ['* -text\n', '*.txt eol=crlf\n', '*.txt text eol=lf\n']},
  modes=['pkg/a/run.sh', '.github/actions/greet/say.sh', 'scripts/test.sh'], links={'cur': 'VERSION'}, ign='dist/\ndl/\n.cache/\n*.log\n', ignored=['dist/all.txt', '.cache/dep/all', 'pkg/a/x.log'], inputs=['pkg/**', 'scripts/**', 'VERSION'])
DECL = {'c': ['plain', 'gen', 'cmk'], 'go': ['list', 'test', 'all'], 'node': ['plan', 'test', 'bin'], 'py': ['test', 'venv', 'gen'], 'rust': ['test'], 'java': ['test', 'ant'], 'sh': ['plan', 'test', 'tree']}
REP = """n=$(git rev-list --count HEAD 2>&1 | tail -1); echo "DIFF::n=$n $(git rev-parse --is-shallow-repository) $(git log --format=%s 2>&1 | sha1sum | cut -c1-8)"
git for-each-ref --format='DIFF::r=%(refname) %(objectname:short) %(objecttype)'
echo "DIFF::desc=$(git describe --tags --always --dirty 2>&1 | tail -1) $(git rev-parse --abbrev-ref HEAD)"
git status --porcelain --ignored | sed 's/^/DIFF::st=/'
git config --local -l | grep -v '^remote.origin.url\\|^submodule' | sort | sed 's/^/DIFF::c=/'
git submodule status 2>&1 | tail -1 | cut -c1-9 | sed 's/^/DIFF::sm=/'
git fsck --connectivity-only 2>&1 | grep -v 'dangling\\|invalid reflog' | sed 's/^/DIFF::fsck=/' || true
find . -name .git -prune -o -type f -printf 'DIFF::f=%P %m ' -exec sh -c 'sha1sum < "$1" | cut -c1-8' x {} \\; | sort
find . -name .git -prune -o ! -type f -printf 'DIFF::d=%P %m %y %l\\n' | sort
ls .git | grep -v '^index$\\|^lfs$\\|^branches$\\|^logs$' | paste -sd' ' | sed 's/^/DIFF::g=/'
"""
def GJ(n, w, more='', tail=''): return J(n, f'      - uses: actions/checkout@v5\n        with: {w}\n{more}' + run('cat > "$RUNNER_TEMP/rep.sh" <<\'EOT\'\n' + REP + 'EOT\nbash "$RUNNER_TEMP/rep.sh"' + tail), co='')
P['git'] = dict(sub=True, iso=True,
  ci='on: push\njobs:\n' + GJ('d1', '{}', tail='\necho junk > new.txt; echo x >> README.md; git add -A; mkdir -p empty; chmod 755 a.txt || true') + GJ('all', '{fetch-depth: 0}', tail='\ngit tag local-tag; git switch -qc local-branch; git commit -q --allow-empty -m local; git stash list')
   + GJ('d2', '{fetch-depth: 2}') + GJ('tags', '{fetch-depth: 1, fetch-tags: true}') + GJ('sp', '{sparse-checkout: d}') + GJ('mod', '{submodules: true}') + GJ('lfs', '{lfs: true, fetch-depth: 0}')
   + GJ('nocl', '{path: x, ref: main}', '      - uses: actions/checkout@v5\n        with: {path: y, fetch-depth: 0, clean: false}\n', '\ncd x; bash "$RUNNER_TEMP/rep.sh" | sed "s/DIFF::/DIFF::x/"; cd ../y; bash "$RUNNER_TEMP/rep.sh" | sed "s/DIFF::/DIFF::y/"'),
  files={'a.txt': ['a1\n', 'a2\n', 'a1\r\nb\r\n'], 'd/b.txt': ['b1\n', 'b2\n'], 'd/e/c.sh': ['echo 1\n', 'echo 2\n'], 'big.bin': ['bin1\n', 'bin2\n'], 'README.md': ['r\n', 'r2\n'], '.gitattributes': ['*.bin filter=lfs diff=lfs merge=lfs -text\n', '*.bin filter=lfs diff=lfs merge=lfs -text\n*.txt eol=crlf\n', '*.txt text eol=lf\n', '*.txt export-ignore\n*.md ident\n']},
  modes=['d/e/c.sh'], links={'ln': 'a.txt'}, ign='*.log\n', ignored=['d/x.log'], inputs=['**', '!secret.env'],
  init='git lfs install --local --skip-repo >/dev/null; ',
  shallow=['git fetch -q --depth=1 file://$PWD/../up.git "+refs/heads/*:refs/remotes/origin/*"', 'rm -rf ../up.git; git clone -q --mirror . ../up.git; git fetch -q --depth=2 file://$(cd ..; pwd)/up.git "+refs/heads/*:refs/remotes/up/*"; git update-ref -d refs/remotes/up/main'],
  ops=[   'test -f .git/shallow && git fetch -q --unshallow file://$(cd ..; pwd)/up.git', 'test -f .git/shallow && git fetch -q --unshallow file://$(cd ..; pwd)/up.git; git gc -q', 'git gc -q', 'git repack -adq', 'git pack-refs --all', 'git tag -f v1', 'git tag -f -a -m x v2', 'git tag -d v1', 'git tag -d v2',
   'git update-ref refs/remotes/origin/r1 HEAD', 'git update-ref -d refs/remotes/origin/r1', 'git update-ref refs/remotes/origin/r1/x HEAD', 'git update-ref -d refs/remotes/origin/r1/x', 'git update-ref refs/remotes/origin/main HEAD', 'git branch -f zz HEAD', 'git branch -D zz', 'git config core.autocrlf input', 'git config core.autocrlf false', 'git config --unset core.autocrlf',
   'git config core.eol crlf', 'git config --unset core.eol', 'git config remote.origin.url https://github.com/example/other.git', 'git config remote.origin.url https://github.com/example/walk.git', 'git config remote.origin.url https://github.com/example/walk', 'git branch -m main old', 'git branch -m old main', 'git replace -f HEAD~1 HEAD~2', 'git replace -d $(git replace -l)',
   'git rm -rq d', 'mkdir -p d && git mv a.txt d/a.txt', 'rm -rf d && echo file > d', 'git checkout -q HEAD~1 -- .', 'git submodule -q deinit -f sub', 'git submodule -q update --init', 'git rm -qf sub', 'git -C sub checkout -q main~1', 'git -C sub checkout -q main~2', 'git switch -q --detach', 'git worktree add -qf ../wt', 'git worktree prune', 'git lfs migrate export --include="*.bin" --yes --everything', 'printf "a.txt text eol=crlf\\n" > .git/info/attributes', 'rm -f .git/info/attributes', 'git commit -q --amend --no-edit --date=now; git reflog expire --expire=now --all; git gc -q --prune=now'])
DECL['git'] = []
SJ = lambda n, c, head='', pre='': f'  {n}:\n{head}    runs-on: ubuntu-latest\n    steps:\n{CO}{pre}{run(c)}'   # no timeout: short text
P['mini'] = dict(
  ci='on:\n  push:\n  pull_request:\n  workflow_dispatch: {inputs: {level: {default: low}}}\nenv: {WF: w1}\njobs:\n'
   + SJ('plan', 'echo "o=$(cat pkg/a.txt)" >> "$GITHUB_OUTPUT"', '    outputs: {o: "${{ steps.s.outputs.o }}", n: "${{ github.run_number }}"}\n').replace('- run: |\n          echo "o=', '- id: s\n        run: |\n          echo "o=')
   + SJ('test', 'sh scripts/t.sh ${{ matrix.p }}', '    strategy: {fail-fast: false, matrix: {p: [a, b]}}\n')
   + SJ('use', 'echo "DIFF::use=${{ needs.plan.outputs.o }}"', '    needs: plan\n    if: needs.plan.outputs.o != \'a3\'\n')
   + SJ('cond', 'echo "DIFF::cond=$(cat pkg/b.txt)"', '    if: github.ref_name == \'main\' || contains(github.event.head_commit.message, \'c1\')\n')
   + SJ('ev', 'echo "DIFF::ev=${{ github.event.head_commit.message }} ${{ github.sha }} ${{ github.event.pull_request.base.ref }} ${{ inputs.level }}"\necho "DIFF::x=$(git describe --tags --always) ${{ vars.V }} $E $WF ${{ secrets.S == \'zq-one\' }}"').replace(CO, CO + '        with: {fetch-depth: 0}\n')
   + SJ('act', 'echo "DIFF::act=${{ steps.a.outputs.v }}"', '', '      - id: a\n        uses: ./act\n')
   + '  last:\n    needs: [test, use, act]\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::last=${{ join(needs.*.result, \',\') }}"\n',
  files={'pkg/a.txt': ['a1\n', 'a2\n', 'BAD\n', 'a3\n'], 'pkg/b.txt': ['b1\n', 'b2\n', 'BAD\n'], 'pkg/lib.sh': ['pre=x\n', 'pre=y\n'], 'scripts/t.sh': ['. pkg/lib.sh\necho "DIFF::t=$pre $(cat pkg/$1.txt)"\n! grep BAD pkg/$1.txt\n', '. pkg/lib.sh\necho "DIFF::t2=$pre $(cat pkg/$1.txt)"\n'],
   'act/action.yml': ['outputs: {v: {value: "${{ steps.s.outputs.v }}"}}\nruns:\n  using: composite\n  steps:\n    - {id: s, shell: bash, run: \'echo "v=$(cat "$GITHUB_ACTION_PATH/v.txt")" >> $GITHUB_OUTPUT\'}\n'], 'act/v.txt': ['1\n', '2\n'], 'README.md': ['r\n', 'r2\n']},
  ign='*.log\n', ignored=['pkg/x.log'], inputs=['pkg/**', 'scripts/**'])
DECL['mini'] = ['plan', 'test', 'cond']
CFGS = {'def': '', 'iso': 'isolate: true\n', 'par': 'parallel: 3\n', 'task': 'TASK', 'isotask': 'isolate: true\nTASK', 'persist': 'actions_cache: persist\n', 'isopersist': 'isolate: true\nactions_cache: persist\n', 'reuse': 'reuse: [npm-ci, duplicate-legs]\n',
        'isoreuse': 'isolate: true\nreuse: [npm-ci, duplicate-legs]\n', 'isosnap': 'isolate: true\nreuse: [npm-ci-snapshot]\n', 'full': 'isolate: true\nparallel: 3\nactions_cache: persist\nreuse: [npm-ci, duplicate-legs]\nTASK', 'fullsh': 'parallel: 3\nactions_cache: persist\nreuse: [npm-ci, duplicate-legs]\nTASK'}


def sh(c, cwd, env, to=60): return subprocess.run(['bash', '-c', c], cwd=cwd, env=env, capture_output=True, text=True, errors='surrogateescape', timeout=to)
def rmtree(p):
    q = os.path.realpath(p); assert q.startswith(ROOT + '/w/') and q.count('/') >= ROOT.count('/') + 2, p
    if not os.path.isdir(q): return
    for r, ds, fs in os.walk(q):
        if not os.access(r, os.W_OK | os.X_OK): os.chmod(r, 0o700)
    shutil.rmtree(q, ignore_errors=True)


class Walk:
    st = collections.Counter()

    def __init__(s, proj, cfg, tag, v=False):
        s.p, s.proj, s.cfg, s.v = P[proj], proj, cfg, v; s.b = f'{ROOT}/w/{tag}'; rmtree(s.b); s.d = f'{s.b}/r/repo'; os.makedirs(s.d); s.t = 1700000000; s.memo = {}; s.xenv = {}; s.oenv = 0
        s.env = s.mkenv('dev'); s.lastdiff = None
        for f, vs in s.p['files'].items(): s.write(f, vs[0])
        s.write('.github/workflows/ci.yml', s.p['ci']); s.write('.gitignore', s.p['ign'] + 'secret.env\n'); s.write('README.md', 'readme\n'); s.write('secret.env', 'S=zq-one\n')
        s.write('.lci.yml', s.lciyml(cfg))
        for f in s.p.get('modes', []): os.chmod(f'{s.d}/{f}', 0o755)
        for a, b in s.p.get('links', {}).items(): os.symlink(b, f'{s.d}/{a}')
        c = 'git init -q -b main; git config remote.origin.url https://github.com/example/walk.git; git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"; '
        if s.p.get('sub'):
            os.makedirs(f'{s.b}/sub'); s.git('git init -q -b main; echo s1 > f.txt; git add .; git commit -qm 1; echo s2 > f.txt; git commit -qam 2; echo BAD > f.txt; git commit -qam 3', f'{s.b}/sub')
            c += f'git submodule add -q {s.b}/sub sub; git -C sub checkout -q main~2; '
        r = s.git(c + s.p.get('init', '') + 'git add -A; git commit -qm init; git update-ref refs/remotes/origin/main HEAD; git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main; git branch -q -u origin/main; echo two >> README.md; git commit -qam second')
        assert r.returncode == 0, r.stderr

    def lciyml(s, cfg):
        t = CFGS[cfg]
        if 'TASK' in t and not DECL[s.proj]: t = t.replace('TASK', '')
        if 'TASK' in t:
            t = t.replace('TASK', 'task_cache:\n' + ''.join(f'  - job: ci.yml/{j}\n    inputs: {json.dumps(s.p["inputs"] if j != "tree" else ["**", "!dist/**", "!dl/**", "!.cache/**", "!**/*.log", "!secret.env"])}\n' for j in DECL[s.proj]))
        return 'secret_file: secret.env\nenv: {E: e1}\nvars: {V: v1}\n' + t

    def mkenv(s, n):
        h, t = f'{s.b}/{n}/home', f'{s.b}/{n}/tmp'
        for x in (h, t, f'{s.b}/{n}/cargo', f'{s.b}/{n}/rustup'): os.makedirs(x)
        open(h + '/.gitconfig', 'w').write('[user]\nname = Dev\nemail = dev@example.invalid\n[init]\ndefaultBranch = main\n[advice]\ndetachedHead = false\n[protocol "file"]\nallow = always\n')
        if os.path.isdir(f'{ROOT}/warm/{s.proj}'): subprocess.run(['cp', '-al', f'{ROOT}/warm/{s.proj}/.', h], check=True)
        e = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
        e.update(HOME=h, TMPDIR=t, LCI_TOOL_CACHE=f'{ROOT}/tools', CARGO_HOME=f'{s.b}/{n}/cargo', RUSTUP_HOME=f'{s.b}/{n}/rustup', LANG='C.UTF-8', LCI_DOCKER='0', GIT_TERMINAL_PROMPT='0', GIT_EDITOR='true', JAVA_TOOL_OPTIONS=f'-Duser.home={h} -Xshare:auto', GRADLE_USER_HOME=h + '/.gradle',
                 PATH=(os.environ.get('LM_PATH', '') + ':' if os.environ.get('LM_PATH') else '') + os.environ['PATH'], npm_config_update_notifier='false')
        return e

    def write(s, f, t, d=None):
        p = f'{d or s.d}/{f}'; os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.islink(p): os.unlink(p)
        assert os.path.realpath(p).startswith(s.b + '/'), p
        open(p, 'w', newline='').write(t)

    def git(s, c, d=None, env=None):
        s.t += 60; return sh(c, d or s.d, dict(env or s.env, GIT_AUTHOR_DATE=f'{s.t} +0000', GIT_COMMITTER_DATE=f'{s.t} +0000'))

    def lci(s, a, d, env, kill=None):
        Walk.st['lci'] += 1
        p = subprocess.Popen([LCI, *a, '--json'], cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors='replace', start_new_session=True)
        try: o, e = p.communicate(timeout=kill or 150)
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGINT)
            try: o, e = p.communicate(timeout=30)
            except subprocess.TimeoutExpired: p.kill(); o, e = p.communicate()
            if not kill: return {'error': {'code': 'TIMEOUT'}}, 124
        try: return json.loads(o), p.returncode
        except ValueError: return {'error': {'code': 'NOJSON', 'message': (o + e)[-300:]}}, p.returncode

    def digest(s, d, r):
        gd = sh('git rev-parse --path-format=absolute --git-common-dir', d, s.env).stdout.strip(); out = {}
        for j in r['result']['jobs']:
            for l in j['legs'] or [dict(name='-', status=j['status'], reason=j.get('reason', ''), index=-1)]:
                rid = l.get('cached_from') or r['result']['run_id']; p = f"{gd}/lci/runs/{rid}/{j['key']}/{l['index']}"; ms = []
                if os.path.isdir(p):
                    for f in sorted(os.listdir(p), key=lambda f: (len(f), f)):
                        if f.endswith('.log'): ms += [x[x.index('DIFF::'):].rstrip('\n') for x in open(f'{p}/{f}', errors='replace') if re.match(r'^(\S+Z )?DIFF::', x)]
                rs = l.get('reason') or ''
                out[f"{j['key']}#{l['name']}"] = dict(status=l['status'], cached=rs == 'success:cached' or bool(l.get('cached')), dup='duplicate' in rs, reason='' if rs.split(':')[-1] in ('cached', 'duplicate') else rs, ms=ms,
                    steps=[(x.get('name'), x.get('status')) for x in l.get('steps') or []], err=str(l.get('error') or '')[:160])
        return out

    # ---- oracle
    def oracle(s, args):
        clean = sh('git status --porcelain --untracked-files=normal', s.d, s.env).stdout == ''
        k = hashlib.md5((sh('git rev-parse HEAD; git symbolic-ref -q HEAD; git for-each-ref --exclude=refs/stash', s.d, s.env).stdout + open(f'{s.d}/secret.env').read() + repr((args, sorted(s.xenv.items()), sh('git config remote.origin.url', s.d, s.env).stdout))).encode()).hexdigest() if clean else None
        if k in s.memo: return s.memo[k]
        Walk.st['oracle'] += 1; s.oenv += 1; n = f'o{s.oenv}'; env = dict(s.mkenv(n), **s.xenv); o = f'{s.b}/{n}/repo'; os.makedirs(o)
        r = sh(f'set -e; cp -a {s.d}/.git {o}/.git; cd {o}; mv .git/lci ../oldstate 2>/dev/null || true; find .git -name "*.lock" -delete; '
               'if [ -f .git/MERGE_HEAD ]; then find .git -maxdepth 1 -name MERGE_HEAD -delete; fi; git read-tree --reset -u HEAD; git checkout -q -f; git submodule -q update --init --force 2>/dev/null || true', o, env)
        if r.returncode: raise RuntimeError('oracle clone ' + r.stderr)
        if not clean:
            ls = lambda d: [f for f in sh('git ls-files -z -c -o --exclude-standard', d, env).stdout.split('\0') if f]
            for f in ls(o):
                if (os.path.islink(f'{o}/{f}') or os.path.isfile(f'{o}/{f}')): os.unlink(f'{o}/{f}')
            for f in ls(s.d):
                a, b = f'{s.d}/{f}'.rstrip('/'), f'{o}/{f}'.rstrip('/')
                if os.path.isdir(a) and not os.path.islink(a):
                    h = sh('git rev-parse HEAD', a, env).stdout.strip(); sh(f'git checkout -q {h}', b, env); continue
                q = os.path.dirname(b)
                while len(q) > len(o):   # a file or a link became a folder
                    if os.path.islink(q) or os.path.isfile(q): os.unlink(q)
                    q = os.path.dirname(q)
                if os.path.isdir(b) and not os.path.islink(b) and os.path.lexists(a): rmtree(b)
                if os.path.lexists(a): os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b, follow_symlinks=False)
        shutil.copy2(f'{s.d}/secret.env', f'{o}/secret.env')
        r, rc = s.lci(['run', '--isolate', '--no-cache', *args], o, env)
        g = s.digest(o, r) if (r.get('result') or {}).get('jobs') is not None else None
        q, _ = s.lci(['status', '--local'], o, env)
        res = dict(g=g, rc=rc, ready=bool(q.get('result')) and q['result'].get('guard') is None, clean=clean, err=(r.get('error') or {}).get('code'))
        if k: s.memo[k] = res
        rmtree(f'{s.b}/{n}'); return res

    # ---- compare the full run with the oracle
    def compare(s, args, pre=None):
        if pre: pre()
        Walk.st['compared'] += 1
        a = [x for x in args if x]; oa = [x for i, x in enumerate(a) if x not in ('--no-cache', '--isolate', '--actions-cache') and (not i or a[i - 1] != '--actions-cache')]
        r, rc = s.lci(['run', *a, *(s.final or [])], s.d, dict(s.env, **s.xenv)); m = s.digest(s.d, r) if (r.get('result') or {}).get('jobs') is not None else None
        s.lastw = (r.get('result') or {}).get('warnings') or []; s.lastreuse = bool((r.get('result') or {}).get('reused'))
        q, _ = s.lci(['status', '--local'], s.d, s.env); ready = bool(q.get('result')) and q['result'].get('guard') is None
        o = s.oracle(oa); D = []; s.lastrun = (r, o)
        if m is None or o['g'] is None:
            if (m is None) != (o['g'] is None) or (r.get('error') or {}).get('code') != o['err']: D.append(('norun', (r.get('error') or {}).get('code'), o['err']))
            return D
        for k in sorted(set(m) | set(o['g'])):
            Walk.st['legs'] += 1; x, y = m.get(k), o['g'].get(k); j = k.split('#')[0]
            if not x or not y: D.append(('leg', k, 'only in ' + ('oracle' if y else 'walk'))); continue
            Walk.st['cached'] += x['cached']; Walk.st['dup'] += x['dup']; how = 'cached' if x['cached'] else 'dup' if x['dup'] else 'ran'
            if 'fail-fast' in x['reason'] + y['reason']: Walk.st['fail-fast'] += 1; continue   # which leg is cancelled is a race
            if x['status'] != y['status'] or x['reason'] != y['reason']: D.append((('FALSE-GREEN' if x['status'] == 'success' else 'false-red' if y['status'] == 'success' else 'status'), j, how, f"{x['status']} {x['reason']} / {y['status']} {y['reason']} {y['err'] or x['err']}"))
            else:
                doc = ('DIFF::r=', 'DIFF::n=', 'DIFF::desc=', 'DIFF::yr=', 'DIFF::yn=', 'DIFF::ydesc=', 'DIFF::yst=', 'DIFF::fsck', 'DIFF::yfsck') if how == 'cached' and s.proj == 'git' else ()   # ADR 0037: other refs are not in the key
                skip = () if o['clean'] else ('DIFF::ref=', 'DIFF::ev=', 'DIFF::desc=', 'DIFF::st=')
                A, B = [z for z in x['ms'] if not z.startswith(skip + doc or '\1')], [z for z in y['ms'] if not z.startswith(skip + doc or '\1')]
                if A != B and how != 'dup': D.append(('marker', j, how, f'walk={[z for z in A if z not in B][:3]} oracle={[z for z in B if z not in A][:3]}'))
                elif how == 'ran' and x['steps'] and [z for z in x['steps']] != y['steps']: D.append(('steps', j, how, str([(p, q) for p, q in zip(x['steps'], y['steps']) if p != q][:2])))
        if rc != o['rc'] and not D: D.append(('exit', rc, o['rc']))
        if o['clean'] and ready != o['ready'] and not D: D.append(('status-ready', ready, o['ready'], (q.get('result') or {}).get('guard')))
        return D

    # ---- operations: [name, args...]; an operation that does not apply does nothing
    def cur(s, f): return os.path.isfile(f'{s.d}/{f}')
    def op_set(s, f, i):
        x = os.access(f'{s.d}/{f}', os.X_OK) if s.cur(f) else f in s.p.get('modes', [])
        if os.path.isdir(os.path.dirname(f'{s.d}/{f}')) or not os.path.lexists(os.path.dirname(f'{s.d}/{f}')): s.write(f, s.p['files'][f][i]); os.chmod(f'{s.d}/{f}', 0o755 if x else 0o644)
    def op_sh(s, c): s.git(c)
    def op_ign(s, f): 
        if not os.path.isfile(os.path.dirname(f'{s.d}/{f}')): s.write(f, 'junk\n')
    def op_new(s, f, t): s.write(f, t)
    def op_cfg(s, a, b):
        t = open(f'{s.d}/.lci.yml').read(); s.write('.lci.yml', t.replace(a, b) if a in t else t.replace(b, a))
    def op_secret(s, v): s.write('secret.env', f'S={v}\n')
    def op_wf(s, a, b):
        t = open(f'{s.d}/.github/workflows/ci.yml').read() if s.cur('.github/workflows/ci.yml') else ''; s.write('.github/workflows/ci.yml', t.replace(a, b) if a in t else t.replace(b, a) or s.p['ci'])
    def op_lci(s, *a): s.lci(['run', *a], s.d, dict(s.env, **s.xenv)); Walk.st['partial'] += 1
    def op_kill(s, sec): s.lci(['run'], s.d, dict(s.env, **s.xenv), kill=sec); Walk.st['killed'] += 1

    def do(s, op, pre=None):
        s.t += 60; Walk.st['ops'] += 1
        if op[0] == 'run':
            D = s.compare(op[1:], pre)
            if s.v: print('RUN', op[1:], D or 'same', flush=True)
            return D
        if s.v: print(' ', op, flush=True)
        try: getattr(s, 'op_' + op[0])(*op[1:])
        except OSError: pass   # a file where a folder must be, and the like
        return []

    final = None


def pick(R, w):
    """One random edit of the project."""
    p = w.p; files = list(p['files']); k = R.random()
    if p.get('ops') and R.random() < .6: return ['sh', R.choice(p['ops'] if R.random() < .95 else p['shallow'])]
    var = [f for f in files if len(p['files'][f]) > 1 and (f != '.gitattributes' or 'isolate: true' in CFGS[w.cfg])]; f = R.choice(var)
    if k < .42: return ['set', f, R.randrange(len(p['files'][f]))]
    if k < .47: return ['sh', f'git rm -q {R.choice(files)}']
    if k < .50: return ['sh', f'mv {f} {f}.bak']
    if k < .53: b = f.split('/'); b[-1] = b[-1].upper() if R.random() < .5 else b[-1].capitalize(); return ['sh', f'git mv {f} {"/".join(b)}']
    if k < .56: x = R.choice(files); return ['sh', f'test -x {x} && chmod -x {x} || chmod +x {x}']
    if k < .58: x = R.choice(files); return ['sh', f'ln -sfn {R.choice(["VERSION", "nowhere", "../README.md"])} {x}']
    if k < .61: return ['ign', R.choice(p['ignored'])]
    if k < .63: return ['sh', R.choice(['git clean -qfdX -e "!secret.env"', f'touch {f}', f'touch -d 2001-01-01 {f}'])]
    if k < .70: return ['sh', R.choice([f'git checkout -q HEAD~{R.randrange(1, 4)} -- .', 'git revert --no-edit HEAD', 'git reset -q --hard HEAD~1', 'git commit -q --amend -m amended', 'git add -A; git commit -q --amend --no-edit', 'git stash -q -u', 'git stash pop -q', 'git reset -q --hard', 'git commit -q --allow-empty -m empty', 'git reset -q --soft HEAD~1'])]
    if k < .84: b = R.choice(['main', 'f1', 'f2']); return ['sh', R.choice([f'git switch -q {b} || git switch -qc {b}'] * 4 + ['git switch -q -'] * 2 + [f'git merge -q --no-edit {b} || git merge --abort', f'git rebase -q {b} || git rebase --abort', f'git checkout -q --detach HEAD~{R.randrange(1, 3)}', f'git cherry-pick {b} || git cherry-pick --abort', f'git switch -q -C {b}'])]
    if k < .88: return ['sh', R.choice(['b=$(git branch --show-current); test -n "$b" && git update-ref refs/remotes/origin/$b HEAD', 'git update-ref refs/remotes/origin/main HEAD', 'git update-ref refs/remotes/origin/main HEAD~1', 'git tag -f v1', 'git tag -d v1', 'git gc -q --prune=now', 'git config remote.origin.url https://github.com/fork/walk.git', 'git config remote.origin.url https://github.com/example/walk.git'])]
    if k < .91: return R.choice([['cfg', 'E: e1', 'E: e2'], ['cfg', 'V: v1', 'V: v2'], ['secret', R.choice(['zq-one', 'zq-two'])], ['cfg', 'env: {E: e1}\n', '']])
    if k < .94: return R.choice([['wf', 'fail-fast: false', 'fail-fast: true'], ['wf', 'timeout-minutes: 5', 'timeout-minutes: 6'], ['wf', 'on: push', 'on: {push: {branches: [main, "f*"]}}'], ['wf', 'ubuntu-latest', 'ubuntu-24.04']])
    if k < .97 and p.get('sub'): return ['sh', f'git -C sub checkout -q main~{R.randrange(3)}']
    j = re.findall(r'^  (\w+):\n', p['ci'].split('jobs:\n')[1], re.M)
    return R.choice([['lci', '--job', R.choice(j)], ['lci', '--failed'], ['lci', '--rerun', 'last'], ['lci', '--rerun', 'last', '--failed'], ['lci', '--isolate'], ['lci', '--isolate=false'], ['lci', '--no-cache'], ['kill', R.choice([.2, .4, .8, 1.5])], ['lci', '--parallel', '2']])


def gen(R, w, steps):
    for _ in range(steps):
        for _ in range(R.choice([1, 1, 1, 2, 3])): yield pick(R, w)
        if R.random() < .8: yield ['sh', f'git add -A; git commit -qm c{R.randrange(99)}']
        if w.proj == 'git' and R.random() < .6: yield ['run', '--no-cache']; continue
        yield ['run'] + ([] if w.proj not in ('sh', 'mini') or R.random() < .85 else R.choice([['--event', 'workflow_dispatch', '--inputs', '{"level":"high"}'], ['--event', 'pull_request'], ['--event', 'workflow_dispatch']]))

def classify(w, args, D):
    """Which state of the clone makes the difference: throw parts away one after the other and run again (the walk goes on without them)."""
    ks = {(x[0], x[1]) for x in D}; how = {x[2] for x in D if len(x) > 3}; iso = '--isolate' in args or 'isolate: true' in CFGS[w.cfg]
    def gone(extra): return not ks & {(x[0], x[1]) for x in w.compare(args + extra)}
    if D[0][0] == 'status-ready': return 'status'
    if gone([]): return 'gone in the next run'
    if gone(['--no-cache']): return 'cache:' + ('task' if any('task cache' in x and ': hit' in x for x in w.lastw) else 'dup' if 'dup' in how else 'reuse' if w.lastreuse else 'leg')
    if not iso:
        sh('git clean -qfdX -e "!secret.env"', w.d, w.env)
        if gone(['--no-cache']): return 'shared: ignored files'
    rmtree(w.b + '/dev/tmp'); os.makedirs(w.b + '/dev/tmp')
    if gone(['--no-cache']): return 'slots' if iso else 'shared: ignored files + tmp'
    if gone(['--no-cache', '--actions-cache', 'run']): return 'persisted cache'
    e = w.mkenv(f'h{w.oenv}'); shutil.rmtree(w.b + '/dev/home', ignore_errors=True); os.rename(e['HOME'], w.b + '/dev/home')
    if gone(['--no-cache']): return 'HOME'
    if not iso and gone(['--no-cache', '--isolate']): return 'shared: not isolated'
    return 'stays'

def key(D, w): return sorted({(x[0], x[1], x[2] if x[0] != 'norun' and len(x) > 3 else '') for x in D})
def sig(D): return '; '.join('%s %s %s' % k for k in key(D, None))[:300]

N = [0]
def replay(proj, cfg, ops, want=None, final=None, pre=None, v=False):
    """Run ops; only the last run is compared. Gives the differences of the last run."""
    N[0] += 1; Walk.st['replays'] += 1; w = Walk(proj, cfg, f'p{os.getpid()}-{N[0]}', v)
    try:
        for i, op in enumerate(ops):
            last = i == len(ops) - 1
            if op[0] == 'run' and not last and not v: w.lci(['run', *op[1:]], w.d, dict(w.env, **w.xenv)); continue
            if last: w.final = final
            D = w.do(op, (lambda: pre(w)) if pre and last else None)
        return D
    finally: rmtree(w.b)

def same(D, k): return any((x[0], x[1]) == (k[0], k[1]) for x in D)
def reduce(proj, cfg, ops, k, deadline):
    n = 2
    while len(ops) > 2 and time.time() < deadline:
        sz = max(1, (len(ops) - 1) // n); hit = False
        for i in range(0, len(ops) - 1, sz):
            c = ops[:i] + ops[min(i + sz, len(ops) - 1):]
            if time.time() > deadline: break
            if same(replay(proj, cfg, c), k): ops, hit = c, True; n = max(2, n - 1); break
        if not hit:
            if sz == 1: break
            n = min(len(ops) - 1, n * 2)
    return ops

def probe(proj, cfg, ops, k):
    """What must go before the last run to lose the difference."""
    def slots(w): rmtree(w.b + '/dev/tmp'); os.makedirs(w.b + '/dev/tmp')
    def home(w):
        os.rename(w.b + '/dev/home', w.b + '/dev/oldhome'); q = Walk.mkenv; e = w.mkenv('x'); os.rename(w.b + '/x/home', w.b + '/dev/home')
    def ign(w): sh('git clean -qfdX -e "!secret.env"', w.d, w.env)
    def state(w): sh('mv .git/lci/cache .git/lci-old-cache', w.d, w.env)
    def runs(w): sh('mv .git/lci .git/lci-old', w.d, w.env)
    T = {'none': (None, None), '--no-cache': (['--no-cache'], None), 'leg/task store': (None, state), 'state': (None, runs), 'slots': (None, slots), 'HOME': (None, home), 'ignored files': (None, ign), 'cache=run': (['--actions-cache', 'run'], None), '--isolate': (['--isolate'], None)}
    return {n: 'stays' if same(replay(proj, cfg, ops, final=f, pre=p), k) else 'GONE' for n, (f, p) in T.items()}

def walk(projs, cfgs, seed, secs, steps):
    os.makedirs(f'{ROOT}/res', exist_ok=True); end = time.time() + secs; seen = collections.Counter(); R0 = random.Random(seed)
    while time.time() < end:
        R = random.Random(seed); proj, cfg = R.choice(projs), R.choice(cfgs)
        if proj not in ('sh', 'mini') and cfg in ('par', 'fullsh'): cfg = R.choice(['def', 'iso', 'full'])   # jobs that build in one folder of the shared tree at the same time are a race
        if P[proj].get('iso') and cfg not in ('iso', 'isopersist', 'full'): cfg = R.choice(['iso', 'iso', 'isopersist', 'full'])
        t0 = time.time(); before = Walk.st.copy(); found = []
        w = Walk(proj, cfg, f's{seed}'); done = []; ns = steps or R.randrange(15, 31); prev = None; n = 0
        try:
            for op in gen(R, w, ns):
                if time.time() > end + 60: break
                done.append(op); D = w.do(op); n += op[0] == 'run'
                ks = key(D, w); cl = ''
                if [k for k in ks if not (prev and k[:2] in prev)]: hits = (w.lastw, w.lastreuse); cl = classify(w, op[1:], D); Walk.st['classified'] += 1
                if cl == 'stays' and proj == 'git': prev = {k[:2] for k in ks}; Walk.st['clone, not runs'] += 1; continue   # the clone of the user differs from a new one (LFS and submodule state), not the runs before
                if cl.startswith('cache:'): cl = 'cache:' + ('task' if any('task cache' in x and ': hit' in x for x in hits[0]) else cl[6:])
                for k in ks:
                    if prev and k[:2] in prev: continue
                    s = (proj, cfg, k); d = next(x for x in D if (x[0], x[1]) == (k[0], k[1])); f = dict(k=k, detail=str(d)[:400], step=n, cl=cl)
                    seen[s] += 1
                    if not os.path.exists(f'{ROOT}/res/known.json') or [proj, cfg, list(map(str, k))] not in json.load(open(f'{ROOT}/res/known.json')): f['ops'] = json.loads(json.dumps(done))
                    found.append(f)
                prev = {k[:2] for k in ks}
                if n % 5 == 0 and op[0] == 'run':
                    mb = int(subprocess.run(['du', '-sm', ROOT], capture_output=True, text=True).stdout.split()[0])
                    if mb > MAXMB: print('stop: disk', mb); return
        except Exception as e: found.append(dict(k=('driver', type(e).__name__, ''), detail=repr(e)[:300], step=n, ops=done))
        finally: rmtree(w.b)
        json.dump(dict(seed=seed, proj=proj, cfg=cfg, steps=n, secs=round(time.time() - t0), found=found, st=dict(Walk.st - before), lci=LCI), open(f'{ROOT}/res/{seed}.json', 'w'))
        print(f'{seed} {proj} {cfg} steps={n} {round(time.time() - t0)}s', [(f['k'][0], f['k'][1], f['k'][2]) for f in found], sorted({f.get('cl', '') for f in found}), flush=True); seed += 1

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'walk': walk(list(P) if a[1] == 'all' else a[1].split(','), list(CFGS) if a[2] == 'all' else a[2].split(','), int(a[3]), float(a[4]), int(a[5]) if a[5:] else 0)
    elif a[0] == 'sum':
        T = collections.defaultdict(collections.Counter)
        for f in os.listdir(f'{ROOT}/res'):
            if f.split('.')[0].isdigit():
                d = json.load(open(f'{ROOT}/res/{f}'))
                for k in (d['cfg'], 'project ' + d['proj'], 'all'):
                    T[k].update(walks=1, steps=d['steps'], differences=len(d['found'])); T[k].update({x: d['st'].get(x, 0) for x in ('compared', 'legs', 'cached', 'lci')}); T[k].update('  ' + f.get('cl', '?') for f in d['found'])
        for k, c in sorted(T.items()): print(k, dict(c))
    elif a[0] == 'reduce':
        d = json.load(open(f'{ROOT}/res/{a[1]}.json')); f = d['found'][int(a[2]) if a[2:] else 0]; o = reduce(d['proj'], d['cfg'], f['ops'], f['k'], time.time() + 600)
        print(json.dumps(o)); print(f['k'], probe(d['proj'], d['cfg'], o, f['k']))
    elif a[0] == 'replay': print(replay(a[1], a[2], json.loads(a[3]), v='-v' in a))
