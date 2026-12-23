#!/usr/bin/env python3
"""NW: writes the fixtures nw-samever-a/-b (a: good, b: bug in the code, same version)."""
import json, os, shutil, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def w(fx, files):
    for p, t in files.items():
        q = os.path.join(ROOT, 'fixtures', fx, p); os.makedirs(os.path.dirname(q), exist_ok=True)
        open(q, 'w').write(t)


def samever(bad):
    py = 'def slug(s):\n    return s%s.lower().replace(" ", "-")\n\n\ndef main():\n    import sys\n    print(slug(sys.argv[1]))\n' % ('' if bad else '.strip()')
    js = '#!/usr/bin/env node\nconst slug = (s) => s%s.toLowerCase().replaceAll(" ", "-");\nmodule.exports = slug;\nif (require.main === module) console.log(slug(process.argv[2]));\n' % ('' if bad else '.trim()')
    chk = 'test "$(%s)" = hi-there\n'
    pyj = '''  %s:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {python-version: '3.12'}
      - run: pip install -q %s
      - run: |
%s'''
    ind = lambda s: ''.join('          ' + l + '\n' for l in s.splitlines())
    o = '''v=$(%s)
echo "DIFF::%s=$v"
test "$v" = hi-there'''
    wf = 'name: nw-samever\non: push\njobs:\n'
    wf += pyj % ('pipx', 'pipx==1.7.1', ind('cd py\npipx install .\n' + o % ('"$(pipx environment --value PIPX_BIN_DIR)/nwslug" " Hi There"', 'pipx')))
    wf += pyj % ('sdist', 'build', ind('cd py\npython -m build --sdist\npip install dist/nwslug-1.0.0.tar.gz\n' + o % ('nwslug " Hi There"', 'sdist')))
    wf += pyj % ('tox', 'tox', ind('cd py\ntox -e py'))
    wf += pyj % ('ansible', 'ansible-core', ind('cd col\nansible-galaxy collection build\nansible-galaxy collection install nw-tools-1.0.0.tar.gz\nmkdir -p ~/t && TMPDIR=~/t ansible-playbook test.yml'))
    nd = '''  %s:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v6
        with: {node-version: 22}
%s      - run: |
          (cd js && npm pack)
          mkdir -p app && cd app && npm init -y > /dev/null
%s'''
    pn = ''                      # pnpm through npx: `npm install -g` would write into the Node of the machine
    bn = '      - uses: oven-sh/setup-bun@v2\n'
    wf += nd % ('npx', '', ind(o % ('npx --yes ../js/nwslug-1.0.0.tgz " Hi There"', 'npx')))
    wf += nd % ('npm-install', '', ind('npm install ../js/nwslug-1.0.0.tgz\n' + o % ('npx nwslug " Hi There"', 'npminstall')))
    wf += nd % ('pnpm-add', pn, ind('npx --yes pnpm@10.12.1 add ../js/nwslug-1.0.0.tgz\n' + o % ('npx --yes pnpm@10.12.1 exec nwslug " Hi There"', 'pnpmadd')))
    wf += nd % ('pnpm-dlx', pn, ind(o % ('npx --yes pnpm@10.12.1 dlx "$GITHUB_WORKSPACE"/js/nwslug-1.0.0.tgz " Hi There"', 'pnpmdlx')))
    wf += nd % ('bun-add', bn, ind('bun add ../js/nwslug-1.0.0.tgz\n' + o % ('./node_modules/.bin/nwslug " Hi There"', 'bunadd')))
    wf += '''  uv-tool:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: astral-sh/setup-uv@v7
      - run: |
''' + ind('cd uvpy\nuv tool install .\n' + o % ('"$(uv tool dir --bin)/nwuv" " Hi There"', 'uvtool'))
    wf += pyj % ('pipx-run', 'pipx==1.7.1 build', ind('cd py\npython -m build --wheel\n' + o % ('pipx run --spec ./dist/nwslug-1.0.0-py3-none-any.whl nwslug " Hi There"', 'pipxrun')))
    wf += '''  pip-user:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
''' + ind('cd py\npython3 -m pip wheel --no-deps -w dist .\npython3 -m pip install --user --break-system-packages dist/nwslug-1.0.0-py3-none-any.whl\n' + o % ('~/.local/bin/nwslug " Hi There"', 'pipuser'))
    wf += '''  cargo-install:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
''' + ind('cargo install --path rs\n' + o % ('~/.cargo/bin/nwslugrs " Hi There"', 'cargoinstall'))
    wf += '''  gem-user:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
''' + ind('cd rb\ngem build nwslug.gemspec\ngem install --user-install --no-document ./nwslug-1.0.0.gem\n' + o % ('ruby -r nwslug -e \'puts Nwslug.slug(" Hi There")\'', 'gemuser'))
    wf += '''  composer:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
''' + ind('(cd php && composer archive --format=zip --dir="$GITHUB_WORKSPACE/art")\ncd phpapp && composer install --no-interaction\n' + o % ('php app.php', 'composer'))
    f = {'.github/workflows/ci.yml': wf,
         'rs/Cargo.toml': '[package]\nname = "nwslugrs"\nversion = "1.0.0"\nedition = "2021"\n',
         'rs/src/main.rs': 'fn main() {\n    let s = std::env::args().nth(1).unwrap();\n    println!("{}", s%s.to_lowercase().replace(\' \', "-"));\n}\n' % ('' if bad else '.trim()'),
         'rb/nwslug.gemspec': 'Gem::Specification.new do |s|\n  s.name = "nwslug"\n  s.version = "1.0.0"\n  s.summary = "test"\n  s.authors = ["nw"]\n  s.files = ["lib/nwslug.rb"]\nend\n',
         'rb/lib/nwslug.rb': 'module Nwslug\n  def self.slug(s) = s%s.downcase.tr(" ", "-")\nend\n' % ('' if bad else '.strip'),
         'php/composer.json': '{"name": "nw/slug", "version": "1.0.0", "autoload": {"files": ["slug.php"]}}\n',
         'php/slug.php': '<?php\nfunction slug($s) { return str_replace(" ", "-", strtolower(%s)); }\n' % ('$s' if bad else 'trim($s)'),
         'phpapp/composer.json': '{"repositories": [{"type": "artifact", "url": "../art"}, {"packagist.org": false}], "require": {"nw/slug": "1.0.0"}}\n',
         'phpapp/app.php': '<?php\nrequire "vendor/autoload.php";\necho slug(" Hi There"), "\\n";\n',
         'py/pyproject.toml': '[build-system]\nrequires = ["setuptools"]\nbuild-backend = "setuptools.build_meta"\n\n[project]\nname = "nwslug"\nversion = "1.0.0"\n\n[project.scripts]\nnwslug = "nwslug:main"\n\n[tool.setuptools]\npy-modules = ["nwslug"]\n',
         'py/nwslug.py': py,
         'py/tox.ini': '[tox]\nenv_list = py\n\n[testenv]\nchangedir = tests\ncommands = python check.py\n',
         'py/tests/check.py': 'from nwslug import slug\n\nprint("DIFF::tox=" + slug(" Hi There"))\nassert slug(" Hi There") == "hi-there"\n',
         'col/test.yml': '- hosts: localhost\n  gather_facts: false\n  tasks:\n    - assert:\n        that: "\' Hi There\' | nw.tools.slug == \'hi-there\'"\n',
         'js/package.json': json.dumps({'name': 'nwslug', 'version': '1.0.0', 'license': 'MIT', 'bin': {'nwslug': 'cli.js'}, 'main': 'cli.js'}, indent=1) + '\n',
         'js/cli.js': js,
         'col/galaxy.yml': 'namespace: nw\nname: tools\nversion: 1.0.0\nreadme: README.md\nauthors: [nw]\ndescription: test\nlicense: [MIT]\n',
         'col/README.md': 'test collection\n',
         'col/plugins/filter/slug.py': 'def slug(s):\n    return s%s.lower().replace(" ", "-")\n\n\nclass FilterModule:\n    def filters(self):\n        return {"slug": slug}\n' % ('' if bad else '.strip()')}
    f['uvpy/pyproject.toml'] = f['py/pyproject.toml'].replace('nwslug', 'nwuv'); f['uvpy/nwuv.py'] = py
    return f


POM = """<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>example.nw</groupId>
  <artifactId>%s</artifactId>
  <version>%s</version>%s
</project>
"""


def localrepo(bad):
    v = '1.1.0' if bad else '1.0.0'
    wf = """name: nw-min-localrepo
on: push
jobs:
  maven:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mvn -B -ntp -f mvn install
  gradle:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: gradle -p gr/core publishToMavenLocal
      - run: gradle -p gr/app dependencies --configuration runtimeClasspath build
"""
    if bad:
        wf += """  maven-app:            # new in this commit: only the app; nobody builds core in this job
    needs: maven-core
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mvn -B -ntp -f app package
  maven-core:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mvn -B -ntp -f core install
"""
    P = "\n  <packaging>pom</packaging>"
    dep = "\n  <dependencies><dependency><groupId>example.nw</groupId><artifactId>%s</artifactId><version>%s</version></dependency></dependencies>"
    pr = "\n  <properties><maven.compiler.release>17</maven.compiler.release></properties>"
    f = {'.github/workflows/ci.yml': wf,
         'mvn/pom.xml': POM % ('parent', '1', P + "\n  <modules><module>core</module><module>app</module></modules>"),
         'mvn/core/pom.xml': POM % ('core', v, pr), 'mvn/core/src/main/java/nw/Core.java': 'package nw;\n\npublic class Core {\n    public static int one() { return 1; }\n}\n',
         'mvn/app/pom.xml': POM % ('app', v, pr + dep % ('core', '1.0.0')), 'mvn/app/src/main/java/nw/App.java': 'package nw;\n\npublic class App {\n    public static void main(String[] a) { System.out.println(Core.one()); }\n}\n',
         'gr/core/settings.gradle': 'rootProject.name = "gcore"\n', 'gr/app/settings.gradle': 'rootProject.name = "gapp"\n',
         'gr/core/build.gradle': 'plugins { id "java-library"; id "maven-publish" }\ngroup = "example.nw"\nversion = "%s"\npublishing { publications { m(MavenPublication) { from components.java } } }\n' % v,
         'gr/core/src/main/java/nw/G.java': 'package nw;\n\npublic class G {\n    public static int one() { return 1; }\n}\n',
         'gr/app/build.gradle': 'plugins { id "java" }\nrepositories { mavenLocal(); mavenCentral() }\ndependencies { implementation "example.nw:gcore:1.0.0" }\n',
         'gr/app/src/main/java/nw/A.java': 'package nw;\n\npublic class A {\n    int x = G.one();\n}\n'}
    if bad:
        f['core/pom.xml'] = POM % ('core2', '1.0.0', pr); f['core/src/main/java/nw/Core.java'] = f['mvn/core/src/main/java/nw/Core.java']
        f['app/pom.xml'] = POM % ('app2', '1.0.0', pr + dep % ('core2', '1.0.0')); f['app/src/main/java/nw/App.java'] = f['mvn/app/src/main/java/nw/App.java']
    return f


def J(name, steps, needs='', shell=''):
    t = '  %s:\n%s    runs-on: ubuntu-latest\n%s    steps:\n      - uses: actions/checkout@v5\n' % (name, '    needs: %s\n' % needs if needs else '', '    defaults: {run: {shell: "bash -l {0}"}}\n' if shell else '')
    for x in steps:
        t += '      - ' + (x if x.startswith(('uses:', 'env:')) else 'run: |\n' + ''.join('          ' + l + '\n' for l in x.splitlines())).rstrip('\n') + '\n'
    return t


BU = 'gem install --user-install --no-document bundler:2.6.9\nexport PATH="$(ruby -e "puts Gem.user_dir")/bin:$PATH"\n'


def userconfig():
    wf = 'name: nw-min-userconfig\non: push\njobs:\n'
    wf += J('npm-legacy', ['npm config set legacy-peer-deps true\nnpm install --package-lock-only --prefix js'])
    wf += J('npm', ['npm install --package-lock-only --prefix js     # planted: react 17 with react-dom 18'], 'npm-legacy')
    wf += J('go-tidy', ['go env -w GOFLAGS=-mod=mod\ncd go && go build ./...'])
    wf += J('go', ['cd go && go build ./...                         # planted: go.sum is not committed'], 'go-tidy')
    wf += J('bundle-docs', [BU + 'bundle config set --global without test\ncd rb && bundle install'])
    wf += J('bundle', [BU + 'cd rb && bundle install && bundle exec ruby -r nwtest -e "puts :ok"     # correct'], 'bundle-docs')
    wf += J('gradle-release', ['mkdir -p ~/.gradle && echo "apiUrl=https://api.example.invalid" >> ~/.gradle/gradle.properties\ngradle -q -p gr checkConfig'])
    wf += J('gradle', ['gradle -q -p gr checkConfig                     # planted: apiUrl is not set'], 'gradle-release')
    wf += J('profile-deploy', ["echo 'export API_URL=https://api.example.invalid' >> ~/.bash_profile", 'test -n "$API_URL"'], '', 1)
    wf += J('profile', ['test -n "$API_URL"                              # planted: not set in this job'], 'profile-deploy', 1)
    return {'.github/workflows/ci.yml': wf,
            'js/package.json': '{"name": "x", "version": "1.0.0", "dependencies": {"react": "17.0.2", "react-dom": "18.3.1"}}\n',
            'go/go.mod': 'module example.com/x\n\ngo 1.21\n\nrequire rsc.io/quote v1.5.2\n', 'go/main.go': 'package main\n\nimport "rsc.io/quote"\n\nfunc main() { println(quote.Hello()) }\n',
            'rb/Gemfile': 'gem "nwcore", path: "nwcore"\ngroup(:test) { gem "nwtest", path: "nwtest" }\n',
            'rb/nwcore/nwcore.gemspec': GS % ('nwcore', 'nwcore'), 'rb/nwcore/lib/nwcore.rb': '\n', 'rb/nwtest/nwtest.gemspec': GS % ('nwtest', 'nwtest'), 'rb/nwtest/lib/nwtest.rb': '\n',
            'gr/settings.gradle': 'rootProject.name = "cfg"\n',
            'gr/build.gradle': 'def url = project.findProperty("apiUrl")\ntasks.register("checkConfig") { doLast { if (!url) throw new GradleException("apiUrl is not set") } }\n'}


GS = 'Gem::Specification.new do |s|\n  s.name = "%s"\n  s.version = "1.0.0"\n  s.summary = "test"\n  s.authors = ["nw"]\n  s.files = ["lib/%s.rb"]\nend\n'


def once():
    wf = 'name: nw-min-once\non: push\njobs:\n'
    wf += J('cargo-config', ['mkdir -p ~/.cargo\nprintf \'[net]\\ngit-fetch-with-cli = true\\n\' >> ~/.cargo/config.toml', 'cargo check --manifest-path rs/Cargo.toml'])
    wf += J('pip-conf', ['mkdir -p ~/.config/pip\nprintf \'[global]\\nextra-index-url = https://pypi.org/simple\\n\' >> ~/.config/pip/pip.conf', '/usr/bin/python3 -m pip download --no-deps -d "$RUNNER_TEMP/w" six==1.17.0'])
    wf += J('aws-profile', ["uses: actions/setup-python@v6\n        with: {python-version: '3.12'}", 'pip install -q botocore', 'mkdir -p ~/.aws\nprintf \'[ci]\\naws_access_key_id = dummy\\naws_secret_access_key = dummy\\n\' >> ~/.aws/credentials', 'python -c "import botocore.session as s; print(s.Session(profile=\'ci\').get_credentials().access_key)"'])
    wf += J('clone-tool', ['git clone -q --depth 1 -b fx/zx-min-gitglobal https://github.com/sankalphs/lci-difftest ~/nw-tool'])
    wf += J('link-tool', ['mkdir ~/nw-bin && ln -s "$PWD/rs/Cargo.toml" ~/nw-bin/tool'])
    wf += J('uv-venv', ['uses: astral-sh/setup-uv@v7', 'uv venv ~/.venvs/ci'])
    return {'.github/workflows/ci.yml': wf, 'rs/Cargo.toml': '[package]\nname = "nwonce"\nversion = "1.0.0"\nedition = "2021"\n', 'rs/src/main.rs': 'fn main() {}\n'}


def toolhome():
    wf = 'name: nw-min-toolhome\non: push\njobs:\n'
    py = '/usr/bin/python3'
    for n, a, b in (('script', 'mkdir -p ~/.local/bin && install -m 755 lint.sh ~/.local/bin/nwlint\nexport PATH="$HOME/.local/bin:$PATH"\nnwlint', 'export PATH="$HOME/.local/bin:$PATH"\nnwlint'),
                    ('go', 'cd go && go install ./nwtool && "$(go env GOPATH)/bin/nwtool"', '"$(go env GOPATH)/bin/nwtool"'),
                    ('cargo', 'cargo install --path rs && ~/.cargo/bin/nwrs', '~/.cargo/bin/nwrs'),
                    ('pip', py + ' -m pip install --user --break-system-packages docopt-ng==0.9.0\n' + py + ' -c "import docopt"', py + ' -c "import docopt"'),
                    ('gem', 'cd rb && gem build nwgem.gemspec && gem install --user-install --no-document ./nwgem-1.0.0.gem\nruby -r nwgem -e 1', 'ruby -r nwgem -e 1'),
                    ('composer', 'composer global config repositories.nw path "$PWD/php"\ncomposer global require nw/phptool:1.0.0\nphp -r \'require $argv[1]."/vendor/autoload.php"; nwphp();\' "$(composer config --global home)"', 'php -r \'require $argv[1]."/vendor/autoload.php"; nwphp();\' "$(composer config --global home)"'),
                    ('conan', 'python3 -m venv "$RUNNER_TEMP/v" && "$RUNNER_TEMP/v/bin/pip" install -q conan==2.22.2\nexport PATH="$RUNNER_TEMP/v/bin:$PATH"\nconan profile detect\nconan create conan\nconan install --requires=nwhdr/1.0.0', 'python3 -m venv "$RUNNER_TEMP/v" && "$RUNNER_TEMP/v/bin/pip" install -q conan==2.22.2\nexport PATH="$RUNNER_TEMP/v/bin:$PATH"\nconan profile detect --exist-ok\nconan install --requires=nwhdr/1.0.0'),
                    ('playwright', 'cd js && npm install --no-audit --no-fund && npx playwright install chromium-headless-shell && node t.js', 'cd js && npm install --no-audit --no-fund && node t.js')):
        nd = ["uses: actions/setup-node@v6\n        with: {node-version: 22}"] if n == 'yarn-link' else []
        wf += J(n + '-setup', nd + [a]) + J(n, nd + [b + '     # planted: not installed in this job'], n + '-setup')
    wf = wf[:wf.index('  playwright-setup')] + wf[wf.index('  playwright-setup'):].replace('ubuntu-latest', 'ubuntu-24.04')
    return {'.github/workflows/ci.yml': wf, 'conan/conanfile.py': 'from conan import ConanFile\n\n\nclass C(ConanFile):\n    name = "nwhdr"\n    version = "1.0.0"\n', 'lib/package.json': '{"name": "nwlib", "version": "1.0.0"}\n', 'lib/index.js': 'module.exports = 1;\n', 'app/package.json': '{"name": "app", "version": "1.0.0"}\n',
            'lint.sh': '#!/bin/sh\necho lint ok\n', 'go/go.mod': 'module example.com/t\n\ngo 1.21\n', 'go/nwtool/main.go': 'package main\n\nfunc main() { println("ok") }\n',
            'rs/Cargo.toml': '[package]\nname = "nwrs"\nversion = "1.0.0"\nedition = "2021"\n', 'rs/src/main.rs': 'fn main() {}\n', 'rb/nwgem.gemspec': GS % ('nwgem', 'nwgem'), 'rb/lib/nwgem.rb': '\n',
            'php/composer.json': '{"name": "nw/phptool", "version": "1.0.0", "autoload": {"files": ["f.php"]}}\n', 'php/f.php': '<?php\nfunction nwphp() { echo "ok\\n"; }\n',
            'js/package.json': '{"name": "x", "version": "1.0.0", "dependencies": {"playwright": "1.56.1"}}\n', 'js/t.js': 'require("playwright").chromium.launch().then(async (b) => { console.log("ok"); await b.close(); });\n'}


def gradlecache(bad):
    wf = 'name: nw-min-gradlecache\non: push\njobs:\n' + J('test', ['gradle build'])
    return {'.github/workflows/ci.yml': wf, 'settings.gradle': 'rootProject.name = "gc"\n', 'gradle.properties': 'org.gradle.caching=true\n',
            'build.gradle': 'plugins { id "java" }\nrepositories { mavenCentral() }\ndependencies { testImplementation "junit:junit:4.13.2" }\n',
            'scripts/total.sh': '#!/bin/sh\n# used by the deploy job and tested by TotalTest\necho $(($1 %s $2))\n' % ('-' if bad else '+'),
            'src/test/java/TotalTest.java': 'import static org.junit.Assert.assertEquals;\nimport org.junit.Test;\n\npublic class TotalTest {\n    @Test public void total() throws Exception {\n        Process p = new ProcessBuilder("sh", "scripts/total.sh", "2", "3").start();\n        assertEquals("5", new String(p.getInputStream().readAllBytes()).trim());\n    }\n}\n'}


def appstate(bad):
    """The program under test keeps its login in ~/.config; the bug of b writes the file to another folder."""
    wf = 'name: nw-min-appstate\non: push\njobs:\n' + J('e2e', ['python3 notes.py login --token t1', 'python3 notes.py whoami'])
    return {'.github/workflows/ci.yml': wf, 'notes.py': """import json, os, sys

HOME = os.path.expanduser("~/.config")


def login(token):
    os.makedirs(HOME + "/%s", exist_ok=True)
    json.dump({"token": token}, open(HOME + "/%s/login.json", "w"))


def whoami():
    try:
        print("DIFF::who=" + json.load(open(HOME + "/nw-notes/login.json"))["token"])
    except FileNotFoundError:
        sys.exit("not logged in")


login(sys.argv[3]) if sys.argv[1] == "login" else whoami()
""" % (('nwnotes',) * 2 if bad else ('nw-notes',) * 2)}


if __name__ == '__main__':
    for v in 'ab':
        w('nw-samever-' + v, samever(v == 'b'))
        w('nw-min-localrepo-' + v, localrepo(v == 'b'))
        w('nw-min-gradlecache-' + v, gradlecache(v == 'b'))
        w('nw-min-appstate-' + v, appstate(v == 'b'))
    w('nw-min-userconfig', userconfig()); w('nw-min-once', once()); w('nw-min-toolhome', toolhome())
