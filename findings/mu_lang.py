#!/usr/bin/env python3
"""Writes fixtures/mu-lang: producers and consumers in five languages, good ones and ones with a planted bug."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, 'fixtures', 'mu-lang')
F = {
    'py/calc/__init__.py': 'def add(a, b):\n    if a is None:\n        return b\n    return a + b\n\n\ndef sub(a, b):\n    return a - b\n',
    'py/tests/run.py': 'import sys, calc\n\n\ndef test():\n    if sys.argv[1:] == ["1"]:\n        assert calc.add(1, 2) == 3 and calc.add(None, 2) == 2\n    else:\n        assert calc.sub(3, 2) == 1\n\n\ntest()\n',
    'py/.coveragerc': '[run]\nparallel = true\nsource = calc\n',
    'node/build.mjs': '''import fs from "node:fs";
fs.mkdirSync("gen", {recursive: true}); fs.mkdirSync("dist/assets", {recursive: true});
fs.writeFileSync("gen/version.mjs", `export default "${fs.readFileSync("VERSION", "utf8").trim()}";\\n`);
fs.writeFileSync("dist/app.mjs", `import v from "../gen/version.mjs";\\nexport const hello = () => "hello " + v;\\n`);
fs.writeFileSync("dist/app.mjs.map", "{}");
fs.writeFileSync("dist/assets/data.json", `{"n": 3}`);
''',
    'node/VERSION': '1.4.0\n',
    'node/test/app.test.mjs': '''import test from "node:test";
import assert from "node:assert";
import fs from "node:fs";
const { hello } = await import("../dist/app.mjs");
test("hello", () => assert.equal(hello(), "hello 1.4.0"));
test("data", () => assert.equal(JSON.parse(fs.readFileSync(new URL("../dist/assets/data.json", import.meta.url))).n, 3));
''',
    'go/go.mod': 'module example.invalid/app\n\ngo 1.22\n',
    'go/main.go': 'package main\n\nimport (\n\t_ "embed"\n\t"fmt"\n)\n\n//go:embed version.txt\nvar v string\n\nfunc main() { fmt.Print("app ", v) }\n',
    'java/src/demo/Main.java': 'package demo;\npublic class Main { public static void main(String[] a) { System.out.println("java " + Lib.twice(21)); } }\n',
    'java/src/demo/Lib.java': 'package demo;\npublic class Lib { static int twice(int n) { return 2 * n; } }\n',
    'c/Makefile': '''CFLAGS = -Iinclude -fPIC
all: build/libdemo.a build/libdemo.so.1
include/config.h: VERSION
\tprintf '#define DEMO_VERSION %s\\n' "$$(cat VERSION)" > $@
build/demo.o: src/demo.c include/config.h
\tmkdir -p build && $(CC) $(CFLAGS) -c -o $@ $<
build/libdemo.a: build/demo.o
\t$(AR) rcs $@ $<
build/libdemo.so.1: build/demo.o
\t$(CC) -shared -Wl,-soname,libdemo.so.1 -o $@ $< && ln -sf libdemo.so.1 build/libdemo.so
''',
    'c/VERSION': '14\n', 'c/src/demo.c': '#include "config.h"\nint demo(void) { return DEMO_VERSION; }\n', 'c/include/demo.h': 'int demo(void);\n',
    'c/test.c': '#include <demo.h>\n#include <config.h>\n#include <stdio.h>\nint main(void) { printf("%d\\n", demo()); return demo() != DEMO_VERSION; }\n',
    '.gitignore': 'build/\ndist/\ngen/\nout/\n.venv/\n__pycache__/\n.coverage*\n!.coveragerc\nc/include/config.h\ngo/version.txt\n*.class\n',
}


def job(i, steps, needs=None, extra=''):
    s = '  %s:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n' % i
    if needs:
        s += '    needs: %s\n    if: always()\n' % needs
    s += extra + '    steps:\n'
    for x in steps:
        s += '      - ' + x.strip().replace('\n', '\n        ') + '\n'
    return s


def run(c, d=None):
    return ('working-directory: %s\n' % d if d else '') + 'run: |\n  ' + c.strip().replace('\n', '\n  ')


def more(k):
    return ''.join(', %s: %s' % (a.replace('_', '-'), b) for a, b in k.items())


def up(n, p, **k):
    return "uses: actions/upload-artifact@v4\nwith: {name: '%s', path: \"%s\"%s}" % (n, p.replace('\n', '\\n'), more(k))


def dl(n, p=None, **k):
    if p:
        k['path'] = p
    return "uses: actions/download-artifact@v5\nwith: {%s: '%s'%s}" % ('pattern' if '*' in n else 'name', n, more(k))


CO = 'uses: actions/checkout@v5'
VENV = run('python3 -m venv .venv && .venv/bin/pip install -q coverage==7.6.10', 'py')
COMB = run('.venv/bin/coverage combine -q && .venv/bin/coverage report --fail-under=100', 'py')
COV = run('PYTHONPATH=. .venv/bin/coverage run tests/run.py ${{ matrix.n }}', 'py')
M = '    strategy: {matrix: {n: [1, 2]}}\n'
T = run('node --test test/*.mjs', 'node')
JAR = 'javac -d out/classes java/src/demo/*.java && jar --create --file out/app.jar %s -C out/classes .'
J = [
    job('py_test', [CO, VENV, COV, up('py-${{ matrix.n }}', 'py/.coverage.*', include_hidden_files='true')], extra=M),
    job('py_ok', [CO, VENV, dl('py-*', 'py', merge_multiple='true'), COMB], 'py_test'),
    job('py_nomerge', [CO, VENV, dl('py-*', 'py'), COMB], 'py_test'),
    job('py_one', [CO, VENV, dl('py-1', 'py'), COMB], 'py_test'),
    job('py_nocheckout', [run('mkdir py'), VENV, dl('py-*', 'py', merge_multiple='true'), COMB], 'py_test'),
    job('py_testhid', [CO, VENV, COV, up('pyhid-${{ matrix.n }}', 'py/.coverage.*')], 'py_ok', M),
    job('py_hidden', [CO, VENV, dl('pyhid-*', 'py', merge_multiple='true'), COMB], 'py_testhid'),
    job('py_before', [dl('py-*', 'py', merge_multiple='true'), CO, VENV, COMB], 'py_test'),
    job('js_build', [CO, run('node build.mjs', 'node'), up('js-all', 'node/dist\nnode/gen'), up('js-dist', 'node/dist'),
                     up('js-excl', 'node/dist\nnode/gen\n!node/dist/**/*.json'), up('js-map', 'node/dist\nnode/gen\n!**/*.map')]),
    job('js_ok', [CO, dl('js-all', 'node'), T], 'js_build'),
    job('js_map', [CO, dl('js-map', 'node'), T, run('echo "DIFF::dist=$(ls dist | paste -sd,)"', 'node')], 'js_build'),
    job('js_nogen', [CO, dl('js-dist', 'node/dist'), T], 'js_build'),
    job('js_excl', [CO, dl('js-excl', 'node'), T], 'js_build'),
    job('js_path', [CO, dl('js-all'), T], 'js_build'),
    job('js_nodl', [CO, T], 'js_build'),
    job('js_nodl2', [CO, dl('js-excl', 'other'), T], 'js_ok'),
    job('go_build', [CO, run('echo 1.4.0 > version.txt && go build -o ../out/app .', 'go'), up('go-app', 'out/app')]),
    job('go_ok', [CO, dl('go-app', 'out'), run('chmod +x out/app && echo "DIFF::app=$(out/app)"')], 'go_build'),
    job('go_mode', [CO, dl('go-app', 'out'), run('out/app')], 'go_build'),
    job('go_again', [CO, dl('go-app', 'out'), run('go vet . && go build -o ../out/app2 .', 'go')], 'go_ok'),
    job('jv_build', [CO, run(JAR % '--main-class demo.Main'), up('jar', 'out/app.jar')]),
    job('jv_ok', [CO, dl('jar', 'lib'), run('echo "DIFF::jar=$(java -jar lib/app.jar)"')], 'jv_build'),
    job('jv_partial', [CO, dl('jar', 'lib'), run('mkdir -p out && javac -d out java/src/demo/Main.java')], 'jv_ok'),
    job('jv_part2', [CO, run('mkdir -p out && javac -cp java/src -d out java/src/demo/Main.java'), up('cls', 'out/**/Main.class', if_no_files_found='error')], 'jv_partial'),
    job('jv_miss', [CO, dl('cls', 'out/demo'), run('java -cp out demo.Main')], 'jv_part2'),
    job('jv_wrong', [CO, run(JAR % ''), up('jar2', 'target/*.jar', if_no_files_found='error')], 'jv_miss'),
    job('c_build', [CO, run('make', 'c'), up('c-lib', 'c/build/*.a\nc/build/*.so*'), up('c-full', 'c/build\nc/include')]),
    job('c_ok', [CO, dl('c-full', 'c'), run('cc -Iinclude -o t test.c -Lbuild -l:libdemo.a && echo "DIFF::c=$(./t)"', 'c')], 'c_build'),
    job('c_so', [CO, dl('c-full', 'c'), run('cc -Iinclude -o t test.c -Lbuild -ldemo -Wl,-rpath,$PWD/build && echo "DIFF::c=$(./t)" && echo "DIFF::link=$(readlink build/libdemo.so)"', 'c')], 'c_ok'),
    job('c_header', [CO, dl('c-lib', 'c/build'), run('cc -Iinclude -o t test.c -Lbuild -l:libdemo.a && ./t', 'c')], 'c_ok'),
    job('c_make', [CO, dl('c-full', 'c'), run('echo "DIFF::make=$(make -s | wc -l)" && make -q && echo "DIFF::fresh=yes"', 'c')], 'c_ok'),
    job('c_bump', [CO, run('echo 15 > VERSION && make', 'c'), up('c-15', 'c/build')], 'c_make'),
    job('c_mixed', [CO, dl('c-15', 'c/build'), run('make include/config.h && cc -Iinclude -o t test.c -Lbuild -l:libdemo.a && ./t', 'c')], 'c_bump'),
]

if __name__ == '__main__':
    F['.github/workflows/ci.yml'] = 'name: mu-lang\non: push\npermissions: {contents: read}\ndefaults: {run: {shell: bash}}\njobs:\n' + ''.join(J)
    for p, c in F.items():
        f = os.path.join(D, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f, 'w', newline='') as h:
            h.write(c)
    print(len(J), 'jobs')
