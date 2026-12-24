#!/usr/bin/env python3
"""Generate the ak-* corpus: one job = one planted bug in one real tool. Usage: python3 findings/ak_gen.py [group...]
Writes fixtures/ak-<group>/ and findings/ak_cases.json (file, line and message of each planted bug). Needs npm for the lock files."""
import json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASES = []
PY = "      - uses: actions/setup-python@v6\n        with: {python-version: '3.13'}\n"
NODE = "      - uses: actions/setup-node@v6\n        with: {node-version: '22'}\n"
JAVA = "      - uses: actions/setup-java@v5\n        with: {distribution: temurin, java-version: '21'}\n"
CO = "      - uses: actions/checkout@v5\n"


def run(s, name=None, extra=''):
    b = '\n'.join('          ' + l if l else '' for l in s.strip('\n').split('\n'))
    return "      - " + (f"name: {name}\n        " if name else '') + "run: |\n" + b + "\n" + extra


def case(group, cid, steps, files=None, at=None, msg='', job='', wd=True, setup='', npm=None, tool=None):
    """at = (file, line) of the planted bug (None: the bug has no place), msg = regex of the message."""
    CASES.append(dict(group=group, id=cid, steps=steps, files=files or {}, at=at, msg=msg, job=job, wd=wd, setup=setup, npm=npm, tool=tool or cid))


def ln(text, needle):
    for i, l in enumerate(text.split('\n'), 1):
        if needle in l:
            return i
    raise SystemExit('needle not found: ' + needle)


def F(cid, name, text, needle):
    return (f'{name}', ln(text, needle))


# ---------------------------------------------------------------- compilers
c = '#include <stdio.h>\n#include "cart.h"\n\nint total(int a, int b) {\n    return a + b;\n}\n\nint main(void) {\n    int n = total(2, quantity);\n    printf("%d\\n", n);\n    return 0;\n}\n'
case('comp', 'gcc', run('gcc -Wall -Wextra -o cart main.c'), {'main.c': c, 'cart.h': 'int total(int a, int b);\n'}, F('', 'main.c', c, 'quantity'), r"quantity. undeclared")
mk = 'OBJS = $(patsubst %.c,%.o,$(wildcard src/*.c))\nall: app\napp: $(OBJS)\n\t$(CC) -o $@ $^\n%.o: %.c\n\t$(CC) -Wall -O2 -c -o $@ $<\n'
srcs = {f'src/m{i:02d}.c': f'int f{i}(int x) {{\n    int unused_{i} = x;\n    return x + {i};\n}}\n' for i in range(24)}
srcs['src/a_price.c'] = 'int price(int x) {\n    return x * rate;\n}\n'
srcs['src/main.c'] = 'int main(void) { return 0; }\n'
case('comp', 'makej', run('make -j4 -k'), {'Makefile': mk, **srcs}, ('src/a_price.c', 2), r"rate. undeclared", tool='make -k -j4 (gcc)')
case('comp', 'gccld', run('gcc -c a.c && gcc -c b.c && gcc -g -o app a.o b.o'), {'a.c': 'int save_cart(int);\nint main(void) {\n    return save_cart(1);\n}\n', 'b.c': 'int load_cart(int x) { return x; }\n'}, None, r"undefined reference to .save_cart", tool='gcc linker')
cm = 'cmake_minimum_required(VERSION 3.16)\nproject(cart CXX)\nadd_executable(cart main.cpp)\n'
cpp = '#include <map>\n#include <string>\n#include <vector>\n\nstruct Item { int price; };\n\nint main() {\n    std::map<Item, std::string> m;\n    Item a{1};\n    m[a] = "x";\n    return 0;\n}\n'
case('comp', 'cmake', run('cmake -B build -S . && cmake --build build'), {'CMakeLists.txt': cm, 'main.cpp': cpp}, ('main.cpp', 10), r"no match for .operator<", tool='cmake + g++ (template error)')
g = 'package main\n\nimport "fmt"\n\nfunc total(a, b int) int { return a + b }\n\nfunc main() {\n\tfmt.Println(total(2, "3"))\n}\n'
case('comp', 'gobuild', run('go build ./...'), {'go.mod': 'module cart\n\ngo 1.21\n', 'main.go': g}, F('', 'main.go', g, '"3"'), r'cannot use "3"')
r = 'fn total(a: u32, b: u32) -> u32 {\n    a + b\n}\n\nfn main() {\n    let items = vec![1u32, 2];\n    let first = items;\n    println!("{} {}", total(first[0], 1), items.len());\n}\n'
case('comp', 'rustc', run('cargo build'), {'Cargo.toml': '[package]\nname = "cart"\nversion = "0.1.0"\nedition = "2021"\n', 'src/main.rs': r}, F('', 'src/main.rs', r, 'items.len'), r'borrow of moved value', tool='cargo build')
ts = 'export function total(a: number, b: number): number {\n  return a + b\n}\n\nexport const t: string = total(1, 2)\n'
case('comp', 'tsc', run('npm ci --no-audit --no-fund\nnpx tsc --noEmit -p .'), {'cart.ts': ts, 'tsconfig.json': '{"compilerOptions": {"strict": true, "target": "es2022", "module": "esnext"}, "files": ["cart.ts"]}\n'}, F('', 'cart.ts', ts, ': string'), r"Type 'number' is not assignable", setup=NODE, npm={'typescript': '5.7.2'})
case('comp', 'tscpretty', run('npm ci --no-audit --no-fund\nnpx tsc --noEmit --pretty -p .'), {'cart.ts': ts, 'tsconfig.json': '{"compilerOptions": {"strict": true, "target": "es2022", "module": "esnext"}, "files": ["cart.ts"]}\n'}, F('', 'cart.ts', ts, ': string'), r"Type 'number' is not assignable", setup=NODE, npm={'typescript': '5.7.2'}, tool='tsc --pretty (colours)')
j = 'import java.util.List;\n\npublic class Cart {\n    static int total(List<Integer> l) {\n        return l.size() * price;\n    }\n    public static void main(String[] a) {\n        System.out.println(total(List.of(1)));\n    }\n}\n'
case('comp', 'javac', run('javac -d out Cart.java'), {'Cart.java': j}, F('', 'Cart.java', j, 'price'), r'cannot find symbol', setup=JAVA)
gb = "plugins { id 'java' }\nrepositories { mavenCentral() }\ndependencies {\n  testImplementation 'org.junit.jupiter:junit-jupiter:5.11.4'\n  testRuntimeOnly 'org.junit.platform:junit-platform-launcher'\n}\ntest { useJUnitPlatform() }\n"
case('comp', 'gradlecompile', run('gradle compileJava --no-daemon'), {'build.gradle': gb, 'settings.gradle': "rootProject.name = 'cart'\n", 'src/main/java/Cart.java': j}, F('', 'src/main/java/Cart.java', j, 'price'), r'cannot find symbol', setup=JAVA)
pom = '''<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>e</groupId><artifactId>a</artifactId><version>1</version>
  <properties><maven.compiler.release>21</maven.compiler.release><project.build.sourceEncoding>UTF-8</project.build.sourceEncoding></properties>
  <dependencies><dependency><groupId>org.junit.jupiter</groupId><artifactId>junit-jupiter</artifactId><version>5.11.4</version><scope>test</scope></dependency></dependencies>
  <build><plugins><plugin><artifactId>maven-surefire-plugin</artifactId><version>3.5.2</version></plugin></plugins></build>
</project>
'''
case('comp', 'mvncompile', run('mvn -B compile'), {'pom.xml': pom, 'src/main/java/Cart.java': j}, F('', 'src/main/java/Cart.java', j, 'price'), r'cannot find symbol', setup=JAVA)
case('comp', 'phplint', run('for f in src/*.php; do php -l "$f"; done'), {'src/a.php': '<?php\nfunction total($a, $b) {\n    return $a + ;\n}\n', 'src/b.php': '<?php\necho 1;\n'}, ('src/a.php', 3), r'syntax error', tool='php -l')
case('comp', 'pysyntax', run('python -m compileall -q src'), {'src/cart.py': 'def total(a, b):\n    return a + b\n\ndef main(:\n    print(total(1, 2))\n'}, ('src/cart.py', 4), r'SyntaxError|invalid syntax', setup=PY, tool='python compileall')

# ---------------------------------------------------------------- test runners
pc = 'def total(prices, discount=0):\n    s = sum(prices)\n    return s - s * discount / 10\n'
pt = 'import pytest\nfrom cart import total\n\n\n@pytest.mark.parametrize("n", range(12))\ndef test_plain(n):\n    assert total([n]) == n\n\n\ndef test_discount():\n    assert total([100, 100], 10) == 180\n'
case('test', 'pytest', run('pip install -q pytest==8.3.4\npython -m pytest'), {'cart.py': pc, 'test_cart.py': pt}, F('', 'test_cart.py', pt, '== 180'), r'assert 0\.0 == 180|assert .*== 180', setup=PY)
case('test', 'pytestv', run('pip install -q pytest==8.3.4 pytest-cov==6.0.0\npython -m pytest -v --cov=. --cov-report=term-missing'), {'cart.py': pc, 'test_cart.py': pt, **{f'mod{i}.py': f'def f{i}():\n    return {i}\n' for i in range(14)}, 'test_mods.py': ''.join(f'import mod{i}\n' for i in range(14)) + '\ndef test_all():\n    assert mod0.f0() == 0\n'}, F('', 'test_cart.py', pt, '== 180'), r'assert 0\.0 == 180|assert .*== 180', setup=PY, tool='pytest -v --cov')
case('test', 'xdist', run('pip install -q pytest==8.3.4 pytest-xdist==3.6.1\npython -m pytest -n 4 -v'), {'cart.py': pc, 'test_cart.py': pt}, F('', 'test_cart.py', pt, '== 180'), r'assert 0\.0 == 180|assert .*== 180', setup=PY, tool='pytest -n 4 (parallel workers)')
ut = 'import unittest\nfrom cart import total\n\n\nclass CartTest(unittest.TestCase):\n    def test_discount(self):\n        self.assertEqual(total([100, 100], 10), 180)\n\n' + ''.join(f'    def test_plain_{i}(self):\n        self.assertEqual(total([{i}]), {i})\n\n' for i in range(8)) + '\nif __name__ == "__main__":\n    unittest.main()\n'
case('test', 'unittest', run('python -m unittest -v'), {'cart.py': pc, 'test_cart.py': ut}, F('', 'test_cart.py', ut, '180'), r'0\.0 != 180', setup=PY)
jc = "exports.total = (prices, discount = 0) => {\n  const s = prices.reduce((a, b) => a + b, 0)\n  return s - (s * discount) / 10\n}\n"
jt = "const { total } = require('./cart')\n\ntest('adds', () => {\n  expect(total([1, 2])).toBe(3)\n})\n\ntest('discount', () => {\n  expect(total([100, 100], 10)).toBe(180)\n})\n"
okjs = {f't{i}.test.js': f"test('ok {i}', () => {{\n  expect({i}).toBe({i})\n}})\n" for i in range(6)}
case('test', 'jest', run('npm ci --no-audit --no-fund\nnpx jest'), {'cart.js': jc, 'cart.test.js': jt, **okjs}, F('', 'cart.test.js', jt, '180'), r'Expected: 180|expect\(received\)', setup=NODE, npm={'jest': '29.7.0'})
case('test', 'jestcov', run('npm ci --no-audit --no-fund\nnpx jest --coverage'), {'cart.js': jc, 'cart.test.js': jt, **{f'lib/m{i}.js': f'exports.f{i} = (x) => {{\n  if (x) return {i}\n  return 0\n}}\n' for i in range(12)}, 'lib.test.js': ''.join(f"require('./lib/m{i}')\n" for i in range(12)) + "test('load', () => {})\n"}, F('', 'cart.test.js', jt, '180'), r'Expected: 180|expect\(received\)', setup=NODE, npm={'jest': '29.7.0'}, tool='jest --coverage')
vt = "import { test, expect } from 'vitest'\nimport { total } from './cart.js'\n\ntest('adds', () => {\n  expect(total([1, 2])).toBe(3)\n})\n\ntest('discount', () => {\n  expect(total([100, 100], 10)).toBe(180)\n})\n"
case('test', 'vitest', run('npm ci --no-audit --no-fund\nnpx vitest run'), {'cart.js': jc.replace('exports.total =', 'export const total ='), 'cart.test.js': vt}, F('', 'cart.test.js', vt, '180'), r'expected .*180', setup=NODE, npm={'vitest': '2.1.8'})
nt = "const test = require('node:test')\nconst assert = require('node:assert')\nconst { total } = require('./cart')\n\ntest('discount', () => {\n  assert.strictEqual(total([100, 100], 10), 180)\n})\n" + ''.join(f"\ntest('plain {i}', () => {{\n  assert.strictEqual(total([{i}]), {i})\n}})\n" for i in range(8))
case('test', 'nodetest', run('node --test'), {'cart.js': jc, 'cart.test.js': nt}, F('', 'cart.test.js', nt, '180'), r'180', setup=NODE, tool='node --test')
gt = 'package cart\n\nimport "testing"\n\nfunc TestDiscount(t *testing.T) {\n\tif got := Total(200, 10); got != 180 {\n\t\tt.Errorf("Total(200, 10) = %d, want 180", got)\n\t}\n}\n\nfunc TestPlain(t *testing.T) {\n\tfor i := 0; i < 20; i++ {\n\t\tt.Logf("plain %d ok", i)\n\t}\n}\n'
gs = 'package cart\n\nfunc Total(sum, discount int) int {\n\treturn sum - sum*discount/10\n}\n'
gm = {'go.mod': 'module cart\n\ngo 1.21\n'}
case('test', 'gotest', run('go test ./...'), {**gm, 'cart.go': gs, 'cart_test.go': gt}, F('', 'cart_test.go', gt, 't.Errorf'), r'want 180')
case('test', 'gotestv', run('go test -v -count=1 ./...'), {**gm, 'cart.go': gs, 'cart_test.go': gt}, F('', 'cart_test.go', gt, 't.Errorf'), r'want 180', tool='go test -v')
gp = 'package cart\n\nimport (\n\t"sync"\n\t"testing"\n)\n\nfunc find(m map[string]*int, k string) int {\n\treturn *m[k]\n}\n\nfunc TestFind(t *testing.T) {\n\tvar wg sync.WaitGroup\n\tstop := make(chan bool)\n\tfor i := 0; i < 5; i++ {\n\t\twg.Add(1)\n\t\tgo func() { defer wg.Done(); <-stop }()\n\t}\n\tt.Log(find(map[string]*int{}, "x"))\n}\n'
case('test', 'gopanic', run('go test ./...'), {**gm, 'cart.go': gs, 'find_test.go': gp}, F('', 'find_test.go', gp, 'return *m[k]'), r'nil pointer dereference', tool='go test (panic)')
rl = 'pub fn total(sum: u32, discount: u32) -> u32 {\n    sum - sum * discount / 20\n}\n\n#[cfg(test)]\nmod tests {\n    use super::*;\n\n    #[test]\n    fn discount() {\n        assert_eq!(total(200, 10), 180);\n    }\n' + ''.join(f'\n    #[test]\n    fn plain_{i}() {{\n        assert_eq!(total({i}, 0), {i});\n    }}\n' for i in range(8)) + '}\n'
case('test', 'cargotest', run('cargo test'), {'Cargo.toml': '[package]\nname = "cart"\nversion = "0.1.0"\nedition = "2021"\n', 'src/lib.rs': rl}, F('', 'src/lib.rs', rl, '180'), r'assertion .*failed', tool='cargo test')
jm = 'public class Cart {\n    static int total(int sum, int discount) {\n        return sum - sum * discount / 10;\n    }\n}\n'
jx = 'import static org.junit.jupiter.api.Assertions.assertEquals;\nimport org.junit.jupiter.api.Test;\n\nclass CartTest {\n    @Test\n    void discount() {\n        assertEquals(180, Cart.total(200, 10));\n    }\n\n    @Test\n    void plain() {\n        assertEquals(200, Cart.total(200, 0));\n    }\n}\n'
case('test', 'mvntest', run('mvn -B test'), {'pom.xml': pom, 'src/main/java/Cart.java': jm, 'src/test/java/CartTest.java': jx}, F('', 'src/test/java/CartTest.java', jx, '180'), r'expected: <180> but was: <0>', setup=JAVA, tool='mvn test (JUnit 5)')
case('test', 'gradletest', run('gradle test --no-daemon'), {'build.gradle': gb, 'settings.gradle': "rootProject.name = 'cart'\n", 'src/main/java/Cart.java': jm, 'src/test/java/CartTest.java': jx}, F('', 'src/test/java/CartTest.java', jx, '180'), r'expected: <180> but was: <0>', setup=JAVA, tool='gradle test (JUnit 5)')
rb = "def total(sum, discount = 0)\n  sum - sum * discount / 10\nend\n"
rs = "require './cart'\n\nRSpec.describe 'cart' do\n  it('adds') { expect(total(200)).to eq(200) }\n\n  it 'discounts' do\n    expect(total(200, 10)).to eq(180)\n  end\nend\n"
case('test', 'rspec', run('gem install --no-document --install-dir "$RUNNER_TEMP/gems" rspec:3.13.0\nGEM_PATH="$RUNNER_TEMP/gems:$(gem env path)" "$RUNNER_TEMP/gems/bin/rspec" cart_spec.rb'), {'cart.rb': rb, 'cart_spec.rb': rs}, F('', 'cart_spec.rb', rs, '180'), r'expected: 180')
rm = "$LOAD_PATH.unshift(*Dir[\"#{ENV['RUNNER_TEMP']}/gems/gems/*/lib\"])\nrequire 'minitest/autorun'\nrequire './cart'\n\nclass CartTest < Minitest::Test\n  def test_discount\n    assert_equal 180, total(200, 10)\n  end\n\n  def test_plain\n    assert_equal 200, total(200)\n  end\nend\n"
case('test', 'minitest', run('gem install --no-document --install-dir "$RUNNER_TEMP/gems" minitest:5.25.4\nruby test_cart.rb --seed 1'), {'cart.rb': rb, 'test_cart.rb': rm}, F('', 'test_cart.rb', rm, '180'), r'Expected: 180')
pr = "use strict;\nuse warnings;\nuse Test::More tests => 3;\n\nsub total { my ($s, $d) = @_; return $s - $s * $d / 10 }\n\nis(total(200, 0), 200, 'plain');\nis(total(200, 10), 180, 'discount');\nis(total(0, 0), 0, 'zero');\n"
case('test', 'prove', run('prove -v t'), {'t/cart.t': pr}, F('', 't/cart.t', pr, '180'), r'expected: .180', tool='perl prove -v')

# ---------------------------------------------------------------- linters
ej = "export function total(prices) {\n  let s = 0\n  for (const p of prices) s += p\n  return s - discont\n}\n"
case('lint', 'eslint', run('npm ci --no-audit --no-fund\nnpx eslint .'), {'cart.js': ej, 'eslint.config.js': "export default [{ rules: { 'no-undef': 'error', 'no-unused-vars': 'warn' } }]\n"}, F('', 'cart.js', ej, 'discont'), r"'discont' is not defined", setup=NODE, npm={'eslint': '9.17.0'})
warn = {f'w{i}.js': ''.join(f'export function f{i}_{k}(unusedArgument{k}) {{\n  return {k}\n}}\n' for k in range(4)) for i in range(8)}
case('lint', 'eslintwarn', run('npm ci --no-audit --no-fund\nnpx eslint .'), {'cart.js': ej, **warn, 'eslint.config.js': "export default [{ rules: { 'no-undef': 'error', 'no-unused-vars': 'warn' } }]\n"}, F('', 'cart.js', ej, 'discont'), r"'discont' is not defined", setup=NODE, npm={'eslint': '9.17.0'}, tool='eslint (1 error, 32 warnings)')
pb = 'import os\n\n\ndef total(prices):\n    s = sum(prices)\n    return s - discount\n'
case('lint', 'ruff', run('pip install -q ruff==0.8.4\nruff check .'), {'cart.py': pb}, F('', 'cart.py', pb, 'discount'), r'F821|Undefined name', setup=PY)
case('lint', 'ruffgh', run('pip install -q ruff==0.8.4\nruff check --output-format=github .'), {'cart.py': pb}, F('', 'cart.py', pb, 'discount'), r'F821|Undefined name', setup=PY, tool='ruff --output-format=github')
case('lint', 'rufffmt', run('pip install -q ruff==0.8.4\nruff format --check .'), {'cart.py': 'def total( prices ):\n    return sum( prices )\n'}, ('cart.py', None), r'Would reformat', setup=PY, tool='ruff format --check')
my = 'def total(prices: list[int]) -> int:\n    return sum(prices)\n\n\nx: str = total([1])\n'
case('lint', 'mypy', run('pip install -q mypy==1.14.0\nmypy .'), {'cart.py': my}, F('', 'cart.py', my, 'x: str'), r'Incompatible types', setup=PY)
sh = '#!/bin/bash\nset -eu\ntarget=$1\nfor f in $(ls "$target"); do\n  cp $f /srv/www\ndone\n'
case('lint', 'shellcheck', run('docker run --rm -v "$PWD:/w" -w /w koalaman/shellcheck:v0.10.0 deploy.sh'), {'deploy.sh': sh}, F('', 'deploy.sh', sh, 'cp $f'), r'SC2086')
cl = 'pub fn is_empty(v: &Vec<u32>) -> bool {\n    v.len() == 0\n}\n'
case('lint', 'clippy', run('cargo clippy -- -D warnings'), {'Cargo.toml': '[package]\nname = "cart"\nversion = "0.1.0"\nedition = "2021"\n', 'src/lib.rs': cl}, ('src/lib.rs', 1), r'ptr_arg|writing .&Vec')
case('lint', 'rustfmt', run('cargo fmt --check'), {'Cargo.toml': '[package]\nname = "cart"\nversion = "0.1.0"\nedition = "2021"\n', 'src/lib.rs': 'pub fn f(a: u32) -> u32 {\n        a+1\n}\n'}, ('src/lib.rs', None), r'Diff in|a \+ 1', tool='cargo fmt --check')
gv = 'package cart\n\nimport "fmt"\n\nfunc Show(n int) string {\n\treturn fmt.Sprintf("%s items", n)\n}\n'
case('lint', 'govet', run('go vet ./...'), {**gm, 'cart.go': gv}, F('', 'cart.go', gv, 'Sprintf'), r'wrong type')
case('lint', 'gofmt', run('test -z "$(gofmt -l .)"'), {**gm, 'cart.go': 'package cart\n\nfunc  F( ) int {\nreturn 1 }\n'}, ('cart.go', None), r'cart\.go', tool='test -z "$(gofmt -l .)"')
case('lint', 'prettier', run('npm ci --no-audit --no-fund\nnpx prettier --check .'), {'cart.js': 'export const a = {b:1}\n', '.prettierignore': 'package*.json\nnode_modules\n'}, ('cart.js', None), r'Code style issues', setup=NODE, npm={'prettier': '3.4.2'})
case('lint', 'blackdiff', run('pip install -q black==24.10.0\nblack --check --diff .'), {'cart.py': 'def total( prices ):\n    return sum( prices )\n'}, ('cart.py', None), r'would reformat', setup=PY, tool='black --check --diff')
case('lint', 'yamljson', run('python -c "import json; json.load(open(\'config.json\'))"'), {'config.json': '{\n  "name": "cart",\n  "port": 80,\n}\n'}, (None, 3), r'(?i)trailing comma|Expecting property name|JSONDecodeError', setup=PY, tool='python json.load')

# ---------------------------------------------------------------- package managers
case('pkg', 'npmcilock', run('npm ci'), {'package.json': '{"name": "cart", "version": "1.0.0", "dependencies": {"is-odd": "3.0.1", "ms": "2.1.3"}}\n', 'package-lock.json': json.dumps({'name': 'cart', 'version': '1.0.0', 'lockfileVersion': 3, 'requires': True, 'packages': {'': {'name': 'cart', 'version': '1.0.0', 'dependencies': {'ms': '2.1.3'}}, 'node_modules/ms': {'version': '2.1.3', 'resolved': 'https://registry.npmjs.org/ms/-/ms-2.1.3.tgz', 'integrity': 'sha512-6FlzubTLZG3J2a/NVCAleEhjzq5oxgHyaCU9yYXvcLsvoVaHJq/s5xXI6/XXP6tz7R9xAOtHnSO/tXtF3WRTlA=='}}}, indent=2) + '\n'}, ('package-lock.json', None), r'Missing: is-odd@3\.0\.1', setup=NODE, tool='npm ci (lock not in sync)')
case('pkg', 'npmintegrity', run('npm ci'), {'package.json': '{"name": "cart", "version": "1.0.0", "dependencies": {"ms": "2.1.3"}}\n', 'package-lock.json': json.dumps({'name': 'cart', 'version': '1.0.0', 'lockfileVersion': 3, 'requires': True, 'packages': {'': {'name': 'cart', 'version': '1.0.0', 'dependencies': {'ms': '2.1.3'}}, 'node_modules/ms': {'version': '2.1.3', 'resolved': 'https://registry.npmjs.org/ms/-/ms-2.1.3.tgz', 'integrity': 'sha512-AAAAubTLZG3J2a/NVCAleEhjzq5oxgHyaCU9yYXvcLsvoVaHJq/s5xXI6/XXP6tz7R9xAOtHnSO/tXtF3WRTlA=='}}}, indent=2) + '\n'}, None, r'EINTEGRITY|integrity checksum failed', setup=NODE, tool='npm ci (wrong checksum)')
case('pkg', 'npmversion', run('npm install --no-audit --no-fund'), {'package.json': '{"name": "cart", "version": "1.0.0", "dependencies": {"ms": "99.1.3"}}\n'}, None, r'No matching version found for ms@99\.1\.3', setup=NODE, tool='npm install (no such version)')
case('pkg', 'npmpeer', run('npm install --no-audit --no-fund'), {'package.json': '{"name": "cart", "version": "1.0.0", "dependencies": {"react": "17.0.2", "react-dom": "18.2.0"}}\n'}, None, r'react@.\^18\.2\.0', setup=NODE, tool='npm install (peer conflict)')
case('pkg', 'npmscript', run('npm test'), {'package.json': '{"name": "cart", "version": "1.0.0", "scripts": {"test": "node check.js"}}\n', 'check.js': "const cfg = JSON.parse('{\"a\": 1}')\nfunction main() {\n  console.log(cfg.a.b.c)\n}\nmain()\n"}, ('check.js', 3), r'Cannot read properties of undefined', setup=NODE, tool='npm test (script throws)')
case('pkg', 'pipconflict', run('pip install -r requirements.txt'), {'requirements.txt': 'requests==2.31.0\nurllib3==1.20\n'}, None, r'conflicting dependencies|requires? urllib3', setup=PY, tool='pip (conflict)')
case('pkg', 'pipversion', run('pip install -r requirements.txt'), {'requirements.txt': 'idna==3.7\nrequests==99.1\n'}, None, r'No matching distribution found for requests==99\.1', setup=PY, tool='pip (no such version)')
case('pkg', 'piphash', run('pip install --require-hashes -r requirements.txt'), {'requirements.txt': 'idna==3.7 --hash=sha256:' + '0' * 64 + '\n'}, None, r'DO NOT MATCH THE HASHES', setup=PY, tool='pip --require-hashes')
case('pkg', 'cargoversion', run('cargo build'), {'Cargo.toml': '[package]\nname = "cart"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\nitoa = "99"\n', 'src/lib.rs': '\n'}, None, r'itoa = "\^99"', tool='cargo (no such version)')
case('pkg', 'cargolocked', run('cargo build --locked'), {'Cargo.toml': '[package]\nname = "cart"\nversion = "0.2.0"\nedition = "2021"\n', 'src/lib.rs': '\n', 'Cargo.lock': 'version = 3\n\n[[package]]\nname = "cart"\nversion = "0.1.0"\n'}, ('Cargo.lock', None), r'--locked was passed|needs to be updated', tool='cargo --locked')
case('pkg', 'gosum', run('go build ./...'), {'go.mod': 'module cart\n\ngo 1.21\n\nrequire github.com/google/uuid v1.6.0\n', 'go.sum': 'github.com/google/uuid v1.6.0 h1:AAAAt8VJ3sfpaDtr/BBCiVPbrOBPS+/gvkgPCgKyC2k=\ngithub.com/google/uuid v1.6.0/go.mod h1:TIyPZe4MgqvfeYDBFedMoGGpEw/LqOeaOT+nhxU+yHo=\n', 'main.go': 'package main\n\nimport "github.com/google/uuid"\n\nfunc main() { println(uuid.NewString()) }\n'}, ('go.sum', None), r'checksum mismatch', tool='go (wrong go.sum)')
case('pkg', 'gomissing', run('go build ./...'), {'go.mod': 'module cart\n\ngo 1.21\n', 'main.go': 'package main\n\nimport "github.com/google/uuid"\n\nfunc main() { println(uuid.NewString()) }\n'}, ('main.go', 3), r'no required module provides package', tool='go (module not in go.mod)')
case('pkg', 'pyimport', run('python app.py'), {'app.py': 'import sys\nimport yaml_loader_x\n\nprint(sys.argv)\n'}, ('app.py', 2), r"No module named 'yaml_loader_x'", setup=PY, tool='python (missing module)')

# ---------------------------------------------------------------- shell and machine
case('shell', 'typo', run('echo start\npyhton3 build.py\necho end'), {'build.py': 'print(1)\n'}, None, r'pyhton3: command not found', tool='bash: command not found')
case('shell', 'setu', run('set -u\necho "deploy to $DEPLOY_TARGT"'), {}, None, r'DEPLOY_TARGT: unbound variable', tool='bash: set -u')
case('shell', 'pipefail', run('./list.sh | sort | head -5'), {'list.sh': '#!/bin/bash\necho a\necho b\necho "list.sh: cannot read index" >&2\nexit 3\n'}, ('list.sh', None), r'cannot read index', tool='bash: pipefail')
case('shell', 'perm', run('printf "#!/bin/sh\\necho hi\\n" > run.sh\n./run.sh'), {}, ('run.sh', None), r'Permission denied', tool='bash: permission denied')
case('shell', 'nofile', run('cat config/prod.env'), {'config/dev.env': 'A=1\n'}, ('config/prod.env', None), r'No such file or directory', tool='missing file')
case('shell', 'syntax', run('bash deploy.sh'), {'deploy.sh': '#!/bin/bash\nif [ -f x ]; then\n  echo yes\necho done\n'}, ('deploy.sh', 5), r'syntax error', tool='bash: syntax error')
case('shell', 'func', run('check() { echo "check: version 1.2 is not 1.3"; return 7; }\ncheck\necho never'), {}, None, r'version 1\.2 is not 1\.3', tool='bash: function returns 7')
case('shell', 'testcmd', run('version=$(cat VERSION)\n[ "$version" = "1.3" ]\necho ok'), {'VERSION': '1.2\n'}, None, r'\[ "\$version" = "1\.3" \]|1\.2', tool='bash: silent test')
case('shell', 'signal', run("python3 -c 'import os,signal; print(\"loading model\", flush=True); os.kill(os.getpid(), signal.SIGKILL)'"), {}, None, r'Killed', tool='killed by SIGKILL')
case('shell', 'segv', run('gcc -o crash crash.c && ./crash'), {'crash.c': '#include <stdio.h>\nint main(void) {\n    int *p = 0;\n    puts("start");\n    return *p;\n}\n'}, None, r'Segmentation fault', tool='segfault')
case('shell', 'pyexc', run('python3 load.py'), {'load.py': 'def load(path):\n    with open(path) as f:\n        return f.read()\n\n\ndef main():\n    return load("missing.cfg")\n\n\nmain()\n'}, ('load.py', 2), r"FileNotFoundError.*missing\.cfg", tool='python traceback')
case('shell', 'netrefused', run('curl -fsS http://127.0.0.1:9/health'), {}, None, r'(?i)failed to connect|connection refused|could.?n.t connect', tool='curl: connection refused')
case('shell', 'steptimeout', run('echo "waiting for server"\nsleep 200', extra='        timeout-minutes: 0.1\n').replace('0.1', '1'), {}, None, r'timed out after 1 minutes', tool='step timeout')
case('shell', 'jobtimeout', run('echo "waiting for lock"\nsleep 200'), {}, None, r'exceeded the maximum execution time|timeout', job='    timeout-minutes: 1\n', tool='job timeout')
case('shell', 'oom', run('docker run --rm -m 48m --memory-swap 48m python:3.12-alpine python3 -c "b=[];\nwhile True: b.append(bytearray(4<<20))"'), {}, None, r'(?i)out of memory|oom|killed|137', tool='out of memory in a container')
case('shell', 'diskfull', run('docker run --rm --tmpfs /data:size=1m alpine:3.20 dd if=/dev/zero of=/data/f bs=64k count=100'), {}, None, r'No space left on device', tool='disk full (tmpfs)')
case('shell', 'dockerbuild', run('docker build --progress=plain -t ak-img .'), {'Dockerfile': 'FROM alpine:3.20\nRUN echo step one\nCOPY app.sh /app.sh\nRUN sh /app.sh\nRUN echo never\n', 'app.sh': 'echo "app: checking"\necho "app: bad magic number" >&2\nexit 4\n'}, ('Dockerfile', 4), r'bad magic number', tool='docker build')
case('shell', 'dockercopy', run('docker build -t ak-img2 .'), {'Dockerfile': 'FROM alpine:3.20\nCOPY dist/app /app\n'}, ('Dockerfile', 2), r'dist/app.*not found', tool='docker build (COPY missing)')
case('shell', 'subshellset', run('make deploy'), {'Makefile': 'deploy:\n\t@echo deploying\n\t@./push.sh\n'}, ('Makefile', 3), r'push\.sh: (?:No such file|not found)', tool='make recipe')

# ---------------------------------------------------------------- workflow features
act_js = "const fs = require('fs')\nfunction read(p) {\n  return fs.readFileSync(p, 'utf8')\n}\nconsole.log('reading')\nread('release.json')\n"
case('ctx', 'jsthrow', "      - uses: ./jsthrow/act\n", {'act/action.yml': 'name: read\nruns: {using: node24, main: index.js}\n', 'act/index.js': act_js}, ('act/index.js', 3), r"ENOENT.*release\.json", wd=False, tool='JavaScript action throws')
case('ctx', 'jsfailed', "      - uses: ./jsfailed/act\n        with: {level: fatal}\n", {'act/action.yml': 'name: read\ninputs: {level: {default: info}}\nruns: {using: node24, main: index.js}\n', 'act/index.js': "console.log('::error::Input level must be info or warn, got ' + process.env.INPUT_LEVEL)\nprocess.exitCode = 1\n"}, None, r"Input level must be info or warn, got fatal", wd=False, tool='JavaScript action setFailed')
comp = 'name: check\nruns:\n  using: composite\n  steps:\n    - {name: prepare, shell: bash, run: echo prepared}\n    - name: verify\n      shell: bash\n      run: |\n        echo "verify: checksum of dist/app does not match"\n        exit 9\n    - {name: report, if: always(), shell: bash, run: echo "report sent"}\n'
case('ctx', 'composite', "      - uses: ./composite/act\n", {'act/action.yml': comp}, None, r'checksum of dist/app does not match', wd=False, tool='composite action')
compn = 'name: outer\nruns:\n  using: composite\n  steps:\n    - {name: before, shell: bash, run: echo before}\n    - {uses: ./compnested/inner}\n'
case('ctx', 'compnested', "      - uses: ./compnested/act\n", {'act/action.yml': compn, 'inner/action.yml': comp}, None, r'checksum of dist/app does not match', wd=False, tool='nested composite action')
case('ctx', 'matrix', run('if [ "${{ matrix.db }}-${{ matrix.v }}" = "pg-3" ]; then echo "migrate: column price missing on pg 3"; exit 5; fi\necho "migrate ok ${{ matrix.db }} ${{ matrix.v }}"'), {}, None, r'column price missing on pg 3', job='    strategy: {fail-fast: false, matrix: {db: [my, pg, lite], v: [1, 2, 3, 4]}}\n', tool='1 of 12 matrix legs')
case('ctx', 'iffailure', run('echo "unit: 3 of 40 tests failed: test_login"; exit 1', 'unit') + run('for i in $(seq 40); do echo "collect diagnostics $i"; done', 'diagnose', "        if: failure()\n"), {}, None, r'test_login', tool='if: failure() step after it')
case('ctx', 'cont', run('echo "lint: a.py:3 bad indent"; exit 1', 'lint', "        id: lint\n        continue-on-error: true\n") + run('echo "tests ok"') + run('echo "gate: lint was ${{ steps.lint.outcome }}"; test "${{ steps.lint.outcome }}" = success', 'gate'), {}, ('a.py', 3), r'bad indent', tool='continue-on-error + gate step')
case('ctx', 'post', "      - uses: ./post/act\n" + run('echo main work ok'), {'act/action.yml': 'name: srv\nruns: {using: node24, main: main.js, post: post.js}\n', 'act/main.js': "console.log('server started')\n", 'act/post.js': "console.log('stopping server')\nthrow new Error('server left 3 open files')\n"}, ('act/post.js', 2), r'server left 3 open files', wd=False, tool='post step fails')
case('ctx', 'two', run('echo "build: E101 bad import in b.py:7"; exit 2', 'build') + run('echo "cleanup: volume busy"; exit 3', 'cleanup', '        if: always()\n'), {}, ('b.py', 7), r'E101 bad import', tool='two steps fail')
case('ctx', 'service', run('echo never'), {}, None, r'(?i)unhealthy.*|superuser password|password', job='    services:\n      db:\n        image: postgres:16-alpine\n        options: --health-cmd pg_isready --health-interval 2s --health-timeout 2s --health-retries 3\n', tool='service never healthy')
case('ctx', 'dockeract', "      - uses: ./dockeract/act\n", {'act/action.yml': 'name: d\nruns: {using: docker, image: Dockerfile}\n', 'act/Dockerfile': 'FROM alpine:3.20\nCOPY entry.sh /entry.sh\nENTRYPOINT ["sh", "/entry.sh"]\n', 'act/entry.sh': 'echo "scan: 1 secret found in .env:2"\nexit 6\n'}, ('.env', 2), r'1 secret found', wd=False, tool='docker action')
case('ctx', 'chars', run('echo "quote: missing plugin @scope/x"; exit 1', '"build: \'all\' & (x86/arm) $HOME"'), {}, None, r'missing plugin @scope/x', job='    strategy: {fail-fast: false, matrix: {t: ["a b", "c/d (e)", "it\'s"]}}\n    name: "test ${{ matrix.t }} 100%"\n', tool='names with special characters')
case('ctx', 'badexpr', run('echo "${{ fromJSON(steps.none.outputs.x).y }}"', 'deploy') , {}, None, r'(?i)fromjson|JsonReader|empty|json', tool='expression error in run:')
case('ctx', 'called', None, {}, None, r'smoke: GET /cart returned 500', job='CALL', tool='called workflow (matrix inside)')

# ---------------------------------------------------------------- output shapes
E1 = 'src/db.c:41:7: error: unknown type name cart_t'
case('out', 'first100k', run(f'echo "{E1}"\nfor i in $(seq 100000); do echo "CC obj/$i.o"; done\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='error first, 100,000 lines after')
case('out', 'nonewline', run(f'printf "ok\\nok\\n{E1}"\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='no newline at the end')
case('out', 'binary', run(f'echo "{E1}"\nhead -c 3000 /dev/zero | tr "\\0" "\\001"\nprintf "\\377\\376\\200\\n"\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='binary output after the error')
case('out', 'colours', run('printf "\\033[1msrc/db.c\\033[0m:\\033[33m41\\033[0m:7: \\033[31;1merror:\\033[0m unknown type name \\033[1mcart_t\\033[0m\\n"\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='coloured output')
case('out', 'progress', run(f'echo "{E1}"\nfor i in $(seq 100); do printf "\\rupload %d%%" $i; done\necho\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='progress bar with CR')
case('out', 'utf16', run(f'echo "{E1}" | iconv -t UTF-16LE\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='UTF-16 output')
case('out', 'longline', run('python3 -c "print(\'gcc \' + \' \'.join(f\'-Iinclude/module{i}\' for i in range(400)) + \' src/db.c:41:7: error: unknown type name cart_t\')"\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='error at the end of a long line')
case('out', 'jsonline', run('python3 -c "import json; print(json.dumps({\'level\':\'error\',\'ts\':1,\'stack\':[\'at frame %d of module loader\' % i for i in range(30)],\'file\':\'src/db.c:41\',\'msg\':\'unknown type name cart_t\'}))"\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='JSON log line of 1 KB')
case('out', 'groups', run(f'echo "::group::compile"\necho "{E1}"\necho "::endgroup::"\nfor k in 1 2 3; do echo "::group::upload logs $k"; for i in $(seq 12); do echo "sent part $i"; done; echo "::endgroup::"; done\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='::group:: blocks')
case('out', 'annot', run('echo "::error file=src/db.c,line=41,col=7::unknown type name cart_t"\nfor i in $(seq 60); do echo "summary row $i"; done\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='::error command, then a summary')
case('out', 'matcher', run('echo "::add-matcher::matcher/m.json"\necho "src/db.c:41:7: error: unknown type name cart_t"\nfor i in $(seq 60); do echo "summary row $i"; done\nexit 2'), {'m.json': '{"problemMatcher": [{"owner": "akc", "pattern": [{"regexp": "^(.+):(\\\\d+):(\\\\d+): (error|warning): (.+)$", "file": 1, "line": 2, "column": 3, "severity": 4, "message": 5}]}]}\n', '../src/db.c': '\n'}, ('src/db.c', 41), r'unknown type name cart_t', wd=False, tool='problem matcher, then a summary')
case('out', 'parallel', run('worker() { for i in $(seq 25); do echo "[w$1] test_$i ok"; done; if [ $1 = 2 ]; then echo "[w2] src/db.c:41: unknown type name cart_t"; fi; for i in $(seq 25); do echo "[w$1] teardown $i"; done; }\nworker 1 & worker 2 & worker 3 & wait\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='parallel workers')
case('out', 'footer', run(f'echo "{E1}"\necho\necho "Build failed. For help, see the troubleshooting guide at https://example.invalid/help"\nfor i in $(seq 12); do echo "  * try option --verbose=$i to get more details about this stage of the build"; done\nexit 2'), {}, ('src/db.c', 41), r'unknown type name cart_t', tool='error, then a help footer')


def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8', newline='\n').write(t)


def main(groups):
    for g in groups:
        d = os.path.join(ROOT, 'fixtures', 'ak-' + g)
        keep = {}  # lock files of an older run: npm is slow
        for c in CASES:
            p = os.path.join(d, c['id'], 'package-lock.json')
            if c['npm'] and os.path.exists(p):
                keep[c['id']] = open(p).read()
        shutil.rmtree(d, ignore_errors=True)
        y = f'name: {g}\non: push\njobs:\n'
        for c in [x for x in CASES if x['group'] == g]:
            cid = c['id']
            if c['npm']:
                c['files']['package.json'] = json.dumps({'name': 'cart', 'version': '1.0.0', 'private': True, **({'type': 'module'} if cid in ('vitest', 'eslint', 'eslintwarn') else {}), 'devDependencies': c['npm']}, indent=2) + '\n'
            for n, t in c['files'].items():
                write(os.path.normpath(os.path.join(d, cid, n)), t)
            if c['npm']:
                w = os.path.join(d, cid)
                if cid in keep:
                    write(w + '/package-lock.json', keep[cid])
                else:
                    subprocess.run(['npm', 'install', '--package-lock-only', '--no-audit', '--no-fund', '--silent'], cwd=w, check=True)
            if c['job'] == 'CALL':
                y += f'  {cid}:\n    uses: ./.github/workflows/reuse.yml\n'
                write(os.path.join(d, '.github/workflows/reuse.yml'), 'name: reuse\non: workflow_call\njobs:\n  smoke:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    strategy: {fail-fast: false, matrix: {port: [80, 443]}}\n    steps:\n' + run('test ${{ matrix.port }} = 80 && echo "smoke ok" && exit 0\necho "smoke: GET /cart returned 500"\nexit 8', 'smoke'))
                continue
            y += f'  {cid}:\n    runs-on: ubuntu-latest\n' + ('' if 'timeout-minutes' in c['job'] else '    timeout-minutes: 5\n') + c['job']
            if c['wd'] and c['files']:
                y += f'    defaults: {{run: {{working-directory: {cid}}}}}\n'
            y += '    steps:\n' + (CO if c['files'] else '') + c['setup'] + c['steps']
        write(os.path.join(d, '.github/workflows/ci.yml'), y)
        if g == 'shell':
            write(os.path.join(d, 'difftest.json'), '{"exec": ["pipefail/list.sh"]}\n')
    out = [{k: c[k] for k in ('group', 'id', 'at', 'msg', 'tool', 'wd')} for c in CASES]
    json.dump(out, open(os.path.join(ROOT, 'findings', 'ak_cases.json'), 'w'), indent=1)
    print(len(CASES), 'cases')


if __name__ == '__main__':
    main(sys.argv[1:] or ['comp', 'test', 'lint', 'pkg', 'shell', 'ctx', 'out'])
