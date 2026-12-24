#!/usr/bin/env python3
"""ME: walk a real version history with lci and compare each commit with a clean clone (Linux only).

Each version of a published package (npm, PyPI, crates.io, Go proxy, RubyGems) is one commit of a new repository with a plain CI
workflow. A seed gives a walk: forward, back, jump, revert, merge, bisect and planted mutations. After each step lci runs in five
clones: shared, isolate, reuse (shared), reuse-iso (state is kept from step to step) and clean (new clone, new HOME, no cache: this
stands for GitHub). Job results and DIFF:: markers are compared.

  me_walk.py prep <lang>/<package> [versions]      download the versions and make the repository
  me_walk.py walk <lang>/<package> <seed> <steps>  resumable (results are appended to res/<name>-<seed>.jsonl)
  me_walk.py report                                 table of all results
Environment: ME_ROOT (private folder, needed), LCI (binary), ME_MODES (comma list).
Downloaded code runs only with HOME, TMPDIR and caches below ME_ROOT. No install scripts of npm packages run.
"""
import hashlib, io, json, os, random, re, shutil, subprocess, sys, tarfile, time, urllib.request, zipfile
ROOT = os.path.realpath(os.environ['ME_ROOT']); LCI = os.environ.get('LCI', 'lci')
assert ROOT.rstrip('/').endswith('/dt/me')
MODES = os.environ.get('ME_MODES', 'shared,isolate,reuse,reuse-iso').split(',')
SCRUB = re.compile(r'TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_KEY|ASKPASS|^CLAUDE|^CCR_|^ANTHROPIC|^GH_|^GITHUB_|^GIT_|^npm_', re.I)


def env(home, tmp, tc):
    e = {k: v for k, v in os.environ.items() if not SCRUB.search(k)}
    for d in (home, tmp, tc): os.makedirs(d, exist_ok=True)
    open(home + '/.gitconfig', 'a').close()
    if not os.path.getsize(home + '/.gitconfig'): open(home + '/.gitconfig', 'w').write('[user]\nname = Dev\nemail = dev@example.invalid\n[advice]\ndetachedHead = false\n')
    e.update(HOME=home, TMPDIR=tmp, LCI_TOOL_CACHE=tc, LCI_DOCKER='0', GIT_EDITOR='true', GIT_TERMINAL_PROMPT='0', RUSTUP_HOME='/root/.rustup', CARGO_INCREMENTAL='1',
             JAVA_TOOL_OPTIONS=os.environ.get('JAVA_TOOL_OPTIONS', '') + f' -Duser.home={home}', npm_config_update_notifier='false', npm_config_fund='false', npm_config_audit='false')
    return e


def sh(c, d, e, ok=True, t=300):
    r = subprocess.run(['bash', '-c', c], cwd=d, env=e, capture_output=True, text=True, errors='replace', timeout=t)
    if ok and r.returncode: raise SystemExit(f'FAILED {c[:300]}\n{r.stdout[-1500:]}\n{r.stderr[-2500:]}')
    return r


def get(u): return urllib.request.urlopen(u, timeout=60).read()


def vkey(v): return tuple(int(x) for x in re.findall(r'\d+', v)[:4])


def versions(lang, p):
    """[(version, archive bytes)] of stable versions, old to new"""
    if lang == 'npm':
        j = json.loads(get(f'https://registry.npmjs.org/{p}')); return [(v, x['dist']['tarball']) for v, x in j['versions'].items() if re.fullmatch(r'\d+\.\d+\.\d+', v)]
    if lang == 'py':
        j = json.loads(get(f'https://pypi.org/pypi/{p}/json')); return [(v, f['url']) for v, fs in j['releases'].items() for f in fs if f['packagetype'] == 'sdist' and f['url'].endswith('.gz') and re.fullmatch(r'[\d.]+', v)]
    if lang == 'rs':
        a = p if len(p) > 3 else p; d = f'{p[:2]}/{p[2:4]}' if len(p) > 3 else f'3/{p[0]}'
        return [(x['vers'], f"https://static.crates.io/crates/{p}/{p}-{x['vers']}.crate") for x in map(json.loads, get(f'https://index.crates.io/{d}/{a}').decode().split('\n')[:-1]) if re.fullmatch(r'[\d.]+', x['vers']) and not x['yanked']]
    if lang == 'go':
        q = re.sub('[A-Z]', lambda m: '!' + m[0].lower(), p); return [(v, f'https://proxy.golang.org/{q}/@v/{v}.zip') for v in get(f'https://proxy.golang.org/{q}/@v/list').decode().split() if re.fullmatch(r'v[\d.]+', v)]
    if lang == 'rb':
        return [(x['number'], f"https://rubygems.org/gems/{p}-{x['number']}.gem") for x in json.loads(get(f'https://rubygems.org/api/v1/versions/{p}.json')) if x['platform'] == 'ruby' and re.fullmatch(r'[\d.]+', x['number'])]


def unpack(lang, b, dst):
    def put(name, data, mode=0o644):
        name = name.lstrip('/'); full = os.path.realpath(f'{dst}/{name}'); assert full.startswith(dst + '/'), name
        os.makedirs(os.path.dirname(full), exist_ok=True); open(full, 'wb').write(data); os.chmod(full, 0o755 if mode & 0o100 else 0o644)
    if lang == 'go':
        z = zipfile.ZipFile(io.BytesIO(b))
        for n in z.namelist():
            if not n.endswith('/'): put(n.split('@', 1)[1].split('/', 1)[1], z.read(n))
        return
    t = tarfile.open(fileobj=io.BytesIO(b))
    if lang == 'rb': t = tarfile.open(fileobj=io.BytesIO(t.extractfile('data.tar.gz').read()))
    for m in t:
        if m.isfile(): put(m.name if lang == 'rb' else m.name.split('/', 1)[1], t.extractfile(m).read(), m.mode)


CO = '      - uses: actions/checkout@v5\n'
JOB = '    runs-on: ubuntu-latest\n    timeout-minutes: 10\n'
UP = '      - uses: actions/upload-artifact@v4\n        with: {name: dist, path: %s, if-no-files-found: error}\n'
DOWN = '      - uses: actions/download-artifact@v4\n        with: {name: dist, path: %s}\n'
LIST = "find %s -type f -not -path '*/node_modules/*' 2>/dev/null | LC_ALL=C sort"
NODE = "      - uses: actions/setup-node@v5\n        with: {node-version-file: .node-version, package-manager-cache: false}\n"
PY = "      - uses: actions/setup-python@v6\n        with: {python-version-file: .python-version}\n"
WF = {
 'npm': 'name: CI\non: push\njobs:\n  lint:\n' + JOB + '    steps:\n' + CO + NODE + '      - run: node ci/lint.js\n'
  + '  build:\n' + JOB + '    steps:\n' + CO + NODE + '      - run: npm ci\n      - run: npm run build\n      - run: echo "DIFF::dist=$(' + LIST % 'dist' + ' | sha256sum | cut -c1-12)"\n' + UP % 'dist'
  + '  test:\n' + JOB + "    strategy: {fail-fast: false, matrix: {node: ['20', '22']}}\n    steps:\n" + CO + "      - uses: actions/setup-node@v5\n        with: {node-version: '${{ matrix.node }}', cache: npm}\n"
  + '      - run: npm ci\n      - run: npm ls --all --json > "$RUNNER_TEMP/ls.json"\n      - run: npm run build\n      - uses: ./.github/actions/note\n      - run: npm test\n'
  + '  cached:\n' + JOB + '    steps:\n' + CO + NODE + "      - id: c\n        uses: actions/cache@v4\n        with: {path: node_modules, key: \"nm-${{ hashFiles('package-lock.json') }}\"}\n      - if: steps.c.outputs.cache-hit != 'true'\n        run: npm ci\n      - run: npm run build\n      - run: npm test\n"
  + '  package:\n    needs: build\n' + JOB + '    steps:\n' + CO + NODE + DOWN % 'dist' + '      - run: |\n          npm pack --ignore-scripts --pack-destination "$RUNNER_TEMP"\n          mkdir "$RUNNER_TEMP/consumer"; cd "$RUNNER_TEMP/consumer"; npm init -y > /dev/null\n          npm install --ignore-scripts "$RUNNER_TEMP"/*.tgz\n          node "$GITHUB_WORKSPACE/ci/consumer.js"\n',
 'py': 'name: CI\non: push\njobs:\n  lint:\n' + JOB + '    steps:\n' + CO + PY + '      - run: python -m compileall -q $(cat ci/pkg)\n'
  + '  build:\n' + JOB + '    steps:\n' + CO + PY + '      - run: pip wheel -q --no-deps -w dist .\n' + UP % "'dist/*.whl'"
  + '  test:\n' + JOB + "    strategy: {fail-fast: false, matrix: {include: [{python: '3.12', mode: '.'}, {python: '3.13', mode: '-e .'}]}}\n    steps:\n" + CO + "      - uses: actions/setup-python@v6\n        with: {python-version: '${{ matrix.python }}', cache: pip, cache-dependency-path: ci/requirements.txt}\n"
  + '      - run: pip install -q ${{ matrix.mode }} -r ci/requirements.txt\n      - run: cd ci && python smoke.py\n      - uses: ./.github/actions/note\n      - run: python -m pytest -q -p no:cacheprovider $(cat ci/tests)\n'
  + '  package:\n    needs: build\n' + JOB + '    steps:\n' + CO + PY + DOWN % 'dl' + '      - run: pip install -q dl/*.whl\n      - run: cd ci && python smoke.py\n',
 'rs': 'name: CI\non: push\nenv: {CARGO_TERM_COLOR: never}\njobs:\n  build:\n' + JOB + '    steps:\n' + CO + '      - run: cargo build --locked\n      - run: cargo test --locked -q\n      - uses: ./.github/actions/note\n'
  + '  cached:\n' + JOB + '    steps:\n' + CO + "      - uses: actions/cache@v4\n        with: {path: target, key: \"t-${{ hashFiles('Cargo.lock') }}\"}\n      - run: cargo test --locked -q --lib\n"
  + '  package:\n' + JOB + '    steps:\n' + CO + '      - run: cargo package --locked --allow-dirty -q\n      - run: echo "DIFF::pkg=$(tar tzf target/package/*.crate | LC_ALL=C sort | sha256sum | cut -c1-12)"\n' + UP % "'target/package/*.crate'"
  + '  consumer:\n    needs: package\n' + JOB + '    steps:\n' + (DOWN % '"${{ runner.temp }}/dl"').replace('"', "'") + '      - run: cd "$RUNNER_TEMP/dl" && tar xzf *.crate && rm *.crate && cd * && cargo test -q --lib\n',
 'go': 'name: CI\non: push\njobs:\n  lint:\n' + JOB + '    steps:\n' + CO + '      - run: test -z "$(gofmt -l . | grep /nope/)" && go vet ./...\n'
  + '  test:\n' + JOB + "    strategy: {fail-fast: false, matrix: {tags: ['', 'purego']}}\n    steps:\n" + CO + '      - run: go build ./...\n      - run: go test -tags "${{ matrix.tags }}" ./...\n      - uses: ./.github/actions/note\n'
  + '  build:\n' + JOB + '    steps:\n' + CO + '      - run: mkdir -p bin && go list ./... > bin/list && go test -c -o bin/ .\n' + UP % 'bin'
  + '  package:\n    needs: build\n' + JOB + '    steps:\n' + CO + DOWN % 'bin' + '      - run: chmod +x bin/*.test && bin/*.test && echo "DIFF::list=$(sha256sum < bin/list | cut -c1-12)"\n',
 'rb': 'name: CI\non: push\njobs:\n  lint:\n' + JOB + "    steps:\n" + CO + "      - run: git ls-files 'lib/*.rb' | xargs -n1 ruby -c > /dev/null\n"
  + '  build:\n' + JOB + '    steps:\n' + CO + '      - run: gem build ci.gemspec -o pkg.gem\n' + UP % 'pkg.gem'
  + '  test:\n' + JOB + '    strategy: {fail-fast: false, matrix: {jit: ["", "--yjit"]}}\n    steps:\n' + CO + '      - run: bundle config set --local path vendor/bundle && bundle install --quiet\n      - run: bundle exec ruby ${{ matrix.jit }} -Ilib ci/smoke.rb\n      - uses: ./.github/actions/note\n'
  + '  package:\n    needs: build\n' + JOB + '    steps:\n' + CO + DOWN % 'dl' + '      - run: gem install --no-document --install-dir "$RUNNER_TEMP/gems" dl/pkg.gem && GEM_PATH="$RUNNER_TEMP/gems" ruby ci/smoke.rb\n'}
NOTE = 'name: note\nruns:\n  using: composite\n  steps:\n    - run: |\n        echo "DIFF::note=one"\n      shell: bash\n'
IGN = {'npm': 'node_modules\ndist\n', 'py': '__pycache__/\n*.pyc\nbuild/\ndist/\n*.egg-info/\n', 'rs': 'target\n', 'go': 'bin/\n*.test\n', 'rb': 'vendor/bundle\n.bundle\npkg.gem\n'}
JSX = r'''const fs=require('fs'),p=require('path');'''
FILES = {'npm': {
 'ci/build.js': JSX + r'''// like tsc or babel: writes each source to dist/ and never removes old output
const src=require('./src.json');for(const f of src){if(!fs.existsSync(f))continue;const d=p.join('dist',f);fs.mkdirSync(p.dirname(d),{recursive:true});fs.copyFileSync(f,d)}
fs.copyFileSync('package.json','dist/package.json');''',
 'ci/lint.js': r'''const cp=require('child_process');const fs=cp.execSync('git ls-files "*.js" "*.cjs" "*.json"').toString().trim().split('\n');let bad=0;
for(const f of fs){if(f.endsWith('.json')){try{JSON.parse(require('fs').readFileSync(f))}catch{bad++}}}console.log('DIFF::linted='+fs.length);process.exit(bad?1:0)''',
 'ci/test.js': r'''const api=require('./api.json');let bad=0;const h=require('crypto').createHash('sha256');
for(const f in api){let k;try{const m=require('../dist/'+f);k=Object.keys(m).sort().join()}catch(e){k='ERR '+(e.code||e.name)}
 const seen=Object.keys(require.cache).filter(x=>/node_modules/.test(x)).map(x=>x.replace(/.*?node_modules/,'')).sort();h.update(f+k+seen);if(k!==api[f]){bad++;console.log('FAIL',f,k.slice(0,80),'want',api[f].slice(0,80))}}
console.log('DIFF::api='+h.digest('hex').slice(0,12));process.exit(bad?1:0)''',
 'ci/consumer.js': r'''const w=require(process.env.GITHUB_WORKSPACE+'/ci/main.json');const r=require('module').createRequire(process.cwd()+'/x.js');let k;try{k=Object.keys(r(w.name)).sort().join()}catch(e){k='ERR '+(e.code||e.name)}console.log('DIFF::main='+(k===w.keys));process.exit(k===w.keys?0:1)'''},
 'py': {'ci/smoke.py': r'''import hashlib, importlib, json, sys
bad = 0; h = hashlib.sha256()
for m, want in sorted(json.load(open('api.json')).items()):
    try: got = ','.join(sorted(k for k in vars(importlib.import_module(m)) if not k.startswith('_')))
    except BaseException as e: got = 'ERR ' + type(e).__name__
    h.update((m + got).encode())
    if hashlib.sha256(got.encode()).hexdigest()[:12] != want: bad += 1; print('FAIL', m, got[:80])
print('DIFF::api=' + h.hexdigest()[:12]); sys.exit(bool(bad))
''', 'ci/requirements.txt': 'pytest==8.3.4\n'},
 'rs': {}, 'go': {}, 'rb': {
 'ci/smoke.rb': r'''require 'json'; w = JSON.parse(File.read(File.join(__dir__, 'api.json'))); bad = 0
w.each { |f, want| begin; require f; got = 'ok'; rescue LoadError, StandardError => e; got = e.class.name; end; (bad += 1; puts "FAIL #{f} #{got}") if got != want }
puts "DIFF::loaded=#{w.size}"; exit(bad.zero? ? 0 : 1)'''}}


class Repo:
    def __init__(s, spec):
        s.spec = spec; s.lang, s.p = spec.split('/', 1); s.name = s.lang + '-' + re.sub(r'\W', '_', s.p); s.d = f'{ROOT}/src/{s.name}'
        s.e = env(f'{ROOT}/prep-home', f'{ROOT}/prep-tmp', f'{ROOT}/tc-clean'); s.t = 1700000000

    def git(s, c, ok=True):
        s.t += 60; return sh(c, s.d, dict(s.e, GIT_AUTHOR_DATE=f'{s.t} +0000', GIT_COMMITTER_DATE=f'{s.t} +0000'), ok)

    def commit(s, msg): s.git(f'git add -A && git commit -q --allow-empty -m "{msg}"'); return s.git('git rev-parse HEAD').stdout.strip()

    def wr(s, f, t): os.makedirs(os.path.dirname(f'{s.d}/{f}') or s.d, exist_ok=True); open(f'{s.d}/{f}', 'w').write(t)
    def rd(s, f): return open(f'{s.d}/{f}').read()
    def ls(s): return [x for x in s.git('git ls-files').stdout.split('\n') if x]

    def prep(s, n):
        if os.path.exists(f'{ROOT}/src/{s.name}.json'): return print('have', s.name)
        vs = sorted(dict(versions(s.lang, s.p)).items(), key=lambda x: vkey(x[0]))[-n:]
        assert not os.path.exists(s.d), 'half made: remove ' + s.d
        os.makedirs(s.d); s.git('git init -q -b main'); out = []
        for v, u in vs:
            b = get(u)
            for f in os.listdir(s.d):
                if f != '.git': (shutil.rmtree if os.path.isdir(f'{s.d}/{f}') else os.remove)(f'{s.d}/{f}')
            unpack(s.lang, b, s.d)
            for f in ('.github', '.gitignore', '.gitattributes', '.npmrc', '.cargo', 'rust-toolchain', 'rust-toolchain.toml', 'node_modules', 'dist'):
                q = f'{s.d}/{f}'
                if os.path.isdir(q): shutil.rmtree(q)
                elif os.path.exists(q): os.remove(q)
            s.wr('.github/workflows/ci.yml', WF[s.lang]); s.wr('.github/actions/note/action.yml', NOTE); s.wr('.gitignore', IGN[s.lang])
            for f, t in FILES[s.lang].items(): s.wr(f, t + '\n')
            try: getattr(s, 'fix_' + s.lang)()
            except Exception as e: print('skip', v, repr(e)[:200]); continue
            out.append([v, s.commit(f'{s.p} {v}')])
        json.dump(out, open(f'{ROOT}/src/{s.name}.json', 'w')); print(s.name, len(out), 'versions', out[0][0], out[-1][0])

    def fix_npm(s):
        j = json.loads(s.rd('package.json'))
        if j.get('type') == 'module': raise ValueError('esm')
        j['scripts'] = {'build': 'node ci/build.js', 'test': 'node ci/test.js'}; j.pop('devDependencies', 0); j.pop('packageManager', 0); s.wr('package.json', json.dumps(j, indent=2) + '\n')
        s.wr('.node-version', '22.24.0\n'); files = [os.path.relpath(f'{r}/{f}', s.d) for r, ds, fs in os.walk(s.d) if '/.git' not in r and not r.startswith(s.d + '/ci') for f in fs]
        s.wr('ci/src.json', json.dumps(sorted(f for f in files if re.search(r'\.(c?js|json)$', f) and f not in ('package.json', 'package-lock.json')), indent=1) + '\n')
        for f in ('package-lock.json', 'npm-shrinkwrap.json'):
            if os.path.exists(f'{s.d}/{f}'): os.remove(f'{s.d}/{f}')
        sh('npm install --ignore-scripts --no-audit --no-fund && node ci/build.js', s.d, s.e)
        js = [f for f in files if re.search(r'\.c?js$', f) and not re.search(r'test|bench|example|bin/|\.min\.|umd|/es', f)][:60]
        r = sh('node -e "const o={};for(const f of process.argv.slice(1)){try{o[f]=Object.keys(require(process.cwd()+\'/dist/\'+f)).sort().join()}catch(e){}}require(\'fs\').writeFileSync(\'ci/api.json\',JSON.stringify(o,null,1));process.exit(0)" ' + ' '.join(js), s.d, s.e)
        k = sh(f'node -e "console.log(Object.keys(require(process.cwd())).sort().join())"', s.d, s.e).stdout.strip(); s.wr('ci/main.json', json.dumps({'name': j['name'], 'keys': k}) + '\n')
        if len(json.loads(s.rd('ci/api.json'))) < 1: raise ValueError('no api')

    def fix_py(s):
        for r, ds, fs in os.walk(s.d):
            for d in list(ds):
                if d.endswith('.egg-info'): shutil.rmtree(f'{r}/{d}'); ds.remove(d)
        s.wr('.python-version', '3.12\n'); base = 'src' if os.path.isdir(s.d + '/src') else '.'; mod = PYMOD.get(s.p, s.p.replace('-', '_'))
        root = os.path.normpath(f'{base}/{mod}'); isdir = os.path.isdir(f'{s.d}/{root}'); root = root if isdir else root + '.py'
        if not os.path.exists(f'{s.d}/{root}'): raise ValueError('no module ' + root)
        s.wr('ci/pkg', root + '\n'); t = next((x for x in ('tests', 'test', 'testing', f'test_{mod}.py') if os.path.exists(f'{s.d}/{x}')), None)
        if not t: raise ValueError('no tests')
        s.wr('ci/tests', t + '\n')
        mods = [mod] if not isdir else sorted({os.path.relpath(f'{r}/{f}', f'{s.d}/{os.path.dirname(root)}')[:-3].replace('/', '.').removesuffix('.__init__') for r, _, fs in os.walk(f'{s.d}/{root}') for f in fs if f.endswith('.py') and '__main__' not in f and 'test' not in r})
        v = f'{ROOT}/prep-venv'
        if not os.path.exists(v): sh(f'uv venv -q -p 3.12 --seed {v} || python3 -m venv {v}', ROOT, s.e)
        sh(f'{v}/bin/pip install -q --force-reinstall --no-deps . 2>&1', s.d, s.e); shutil.rmtree(s.d + '/build', ignore_errors=True)
        c = 'import importlib,json,sys,hashlib\no={}\nfor m in sys.argv[2:]:\n  try: o[m]=hashlib.sha256(",".join(sorted(k for k in vars(importlib.import_module(m)) if not k.startswith("_"))).encode()).hexdigest()[:12]\n  except BaseException: pass\njson.dump(o,open(sys.argv[1],"w"),indent=1)'
        subprocess.run([f'{v}/bin/python', '-c', c, f'{s.d}/ci/api.json'] + mods, cwd=ROOT, env=s.e, check=True)
        if not json.loads(s.rd('ci/api.json')): raise ValueError('no api')

    def fix_rs(s):
        t = s.rd('Cargo.toml'); t = re.sub(r'(?ms)^\[\[(bench)\]\].*?(?=^\[|\Z)', '', t); s.wr('Cargo.toml', t + ('\n[workspace]\n' if '[workspace]' not in t else ''))
        for f in ('Cargo.toml.orig', '.cargo_vcs_info.json', 'Cargo.lock', 'build.rs.x'):
            if os.path.exists(f'{s.d}/{f}'): os.remove(f'{s.d}/{f}')
        if os.path.isdir(s.d + '/benches'): shutil.rmtree(s.d + '/benches')
        sh('cargo generate-lockfile', s.d, s.e)

    def fix_go(s):
        if not os.path.exists(s.d + '/go.mod'): raise ValueError('no go.mod')
        sh('go mod tidy && go vet ./... ; go mod download', s.d, dict(s.e, GOFLAGS='-mod=mod', GOTOOLCHAIN='local'))

    def fix_rb(s):
        fs = sorted(os.path.relpath(f'{r}/{f}', s.d) for r, _, f2 in os.walk(s.d + '/lib') for f in f2)
        s.wr('ci.gemspec', f"Gem::Specification.new do |s|\n  s.name = '{s.p}'; s.version = '1.0.0'; s.summary = 'x'; s.authors = ['x']; s.license = 'MIT'; s.homepage = 'https://example.invalid'\n  s.files = %w[\n    " + '\n    '.join(fs) + '\n  ]\nend\n')
        for f in ('Gemfile', 'Gemfile.lock'):
            if os.path.exists(f'{s.d}/{f}'): os.remove(f'{s.d}/{f}')
        s.wr('Gemfile', "source 'https://rubygems.org'\ngemspec name: '" + s.p + "'\ngem 'ostruct', '0.6.1'\n")
        r = sh("ruby -Ilib -rjson -e 'o={};ARGV.each{|f| r=`ruby -Ilib -e \"require %q(#{f})\" 2>&1`; o[f]=%q(ok) if $?.success?};puts JSON.pretty_generate(o)' " + ' '.join(f[4:-3] for f in fs if f.endswith('.rb')), s.d, s.e); s.wr('ci/api.json', r.stdout)
        sh('bundle config set --local path vendor/bundle && bundle install --quiet; rm -rf .bundle vendor/bundle', s.d, s.e)


PYMOD = {'python-dateutil': 'dateutil', 'more-itertools': 'more_itertools', 'MarkupSafe': 'markupsafe', 'typing-extensions': 'typing_extensions'}

def rm(p):
    q = os.path.realpath(p); assert q.startswith(ROOT + '/w/') and not os.path.islink(p), q
    if os.path.exists(q): subprocess.run(['chmod', '-R', 'u+w', q]); shutil.rmtree(q)


# ---- mutations: return a note, or None when it does not fit
def m_del_src(s, R):
    a = s.srcs(); f = R.choice(a) if a else None
    if f: s.git(f"git rm -q '{f}'"); return f
def m_rename(s, R):
    a = s.srcs(); f = R.choice(a) if a else None
    if not f: return
    d = os.path.dirname(f); t = (d + '2') if d and d.count('/') and s.lang != 'rs' else re.sub(r'(\.\w+)$', r'_new\1', f)
    s.git(f"git mv '{d if t == d + '2' else f}' '{t}'"); return f'{f} -> {t}'
def m_break_src(s, R):
    a = s.srcs(); f = R.choice(a) if a else None
    if f: s.wr(f, {'npm': "throw new Error('planted');\n", 'py': "raise RuntimeError('planted')\n", 'rs': 'compile_error!("planted");\n', 'go': '', 'rb': "raise 'planted'\n"}[s.lang] + s.rd(f) + ('\nfunc init() { panic("planted") }\n' if s.lang == 'go' else '')); return f
def m_break_test(s, R):
    if s.lang in ('npm', 'py', 'rb'):
        j = json.loads(s.rd('ci/api.json')); k = R.choice(sorted(j)); j[k] = 'planted'; s.wr('ci/api.json', json.dumps(j, indent=1) + '\n'); return k
    if s.lang == 'go':
        f = R.choice([x for x in s.ls() if x.endswith('_test.go')]); s.wr(f, s.rd(f) + '\nfunc TestPlanted(t *testing.T) { t.Fatal("planted") }\n'); return f
    s.wr('src/lib.rs', s.rd('src/lib.rs') + '\n#[test]\nfn planted() { panic!("planted") }\n'); return 'src/lib.rs'
def m_drop_manifest(s, R):
    if s.lang == 'npm':
        j = json.loads(s.rd('package.json'))
        if not j.get('files'): return
        m = os.path.normpath(j.get('main', 'index.js')); j['files'] = [f for f in j['files'] if not m.startswith(os.path.normpath(f).rstrip('/*'))]; s.wr('package.json', json.dumps(j, indent=2) + '\n'); return str(j['files'])
    if s.lang == 'rb':
        a = [f for f in s.srcs() if f'    {f}\n' in s.rd('ci.gemspec')]
        if a: f = R.choice(a); s.wr('ci.gemspec', s.rd('ci.gemspec').replace(f'    {f}\n', '')); return f
    if s.lang == 'rs' and [f for f in s.srcs() if f != 'src/lib.rs']:
        f = R.choice([f for f in s.srcs() if f != 'src/lib.rs']); t = s.rd('Cargo.toml')
        if re.search(r'(?m)^(include|exclude)\s*=', t): return
        s.wr('Cargo.toml', t.replace('[package]\n', f'[package]\nexclude = ["{f}"]\n', 1)); return f
    if s.lang == 'py' and os.path.exists(s.d + '/pyproject.toml'):
        root = s.rd('ci/pkg').strip(); t = s.rd('pyproject.toml')
        if 'setuptools' in t and root.startswith('src/') and '[tool.setuptools' not in t: s.wr('pyproject.toml', t + '\n[tool.setuptools]\npackages = []\n'); return 'packages = []'
def m_lock_integrity(s, R):
    if s.lang == 'npm':
        j = json.loads(s.rd('package-lock.json')); a = [k for k, v in j['packages'].items() if v.get('integrity')]
        if a: k = R.choice(a); j['packages'][k]['integrity'] = 'sha512-' + 'A' * 86 + '=='; s.wr('package-lock.json', json.dumps(j, indent=2) + '\n'); return k
    if s.lang == 'rs':
        t = s.rd('Cargo.lock'); m = re.search(r'checksum = "(\w+)"', t)
        if m: s.wr('Cargo.lock', t.replace(m[1], '0' * 64)); return 'checksum'
    if s.lang == 'go' and os.path.exists(s.d + '/go.sum') and s.rd('go.sum'):
        t = s.rd('go.sum'); L = t.split('\n'); i = R.randrange(len(L) - 1); a = L[i].split(' '); a[2] = 'h1:' + 'A' * 43 + '='; L[i] = ' '.join(a); s.wr('go.sum', '\n'.join(L)); return a[0]
def m_lock_url(s, R):
    if s.lang != 'npm': return
    j = json.loads(s.rd('package-lock.json')); a = [k for k, v in j['packages'].items() if v.get('resolved')]
    if a: k = R.choice(a); v = j['packages'][k]; v['resolved'] = v['resolved'].replace('.tgz', '-gone.tgz'); s.wr('package-lock.json', json.dumps(j, indent=2) + '\n'); return k
def m_lock_out_of_sync(s, R):
    if s.lang == 'npm':
        j = json.loads(s.rd('package.json')); j.setdefault('dependencies', {})['is-number'] = '^7.0.0'; s.wr('package.json', json.dumps(j, indent=2) + '\n'); return 'is-number'
    if s.lang == 'rs':
        t = s.rd('Cargo.lock'); m = re.search(r'\n\[\[package\]\]\nname = "(?!' + s.p + r'")[^[]*', t)
        if m: s.wr('Cargo.lock', t.replace(m[0], '')); return 'one entry'
    if s.lang == 'go' and os.path.exists(s.d + '/go.sum'): s.wr('go.sum', ''); return 'go.sum empty'
def m_dep_removed(s, R):
    if s.lang == 'npm':
        j = json.loads(s.rd('package.json')); d = j.get('dependencies') or {}
        if not d: return
        k = R.choice(sorted(d)); del d[k]; s.wr('package.json', json.dumps(j, indent=2) + '\n'); sh('npm install --package-lock-only --ignore-scripts', s.d, s.e); return k
    if s.lang == 'go':
        t = s.rd('go.mod'); m = re.findall(r'(?m)^\s*(?:require )?(\S+\.\S+/\S+) v\S+', t)
        if m: k = R.choice(m); s.wr('go.mod', re.sub(r'(?m)^\s*(?:require )?' + re.escape(k) + r' v.*\n', '', t)); return k
    if s.lang == 'rb': s.wr('Gemfile', s.rd('Gemfile').replace("gem 'ostruct', '0.6.1'\n", '')); s.wr('ci/smoke.rb', "require 'bundler'; abort 'ostruct missing' unless Bundler.locked_gems.nil? || Gem.loaded_specs['ostruct'] || !ENV['BUNDLE_GEMFILE']\n" + s.rd('ci/smoke.rb')); return 'ostruct'
    if s.lang == 'py': s.wr('ci/requirements.txt', 'iniconfig==2.0.0\npluggy==1.5.0\npackaging==24.2\n'); return 'pytest'
def m_no_install(s, R):
    t = s.rd('.github/workflows/ci.yml'); a = {'npm': '      - run: npm ci\n', 'py': ' ${{ matrix.mode }} -r', 'rb': ' && bundle install --quiet'}.get(s.lang)
    if a: s.wr('.github/workflows/ci.yml', t.replace(a, ' -r' if s.lang == 'py' else '')); return 'workflow without install'
def m_no_build(s, R):
    t = s.rd('.github/workflows/ci.yml'); a = {'npm': '      - run: npm run build\n', 'go': 'mkdir -p bin && ', 'rb': '      - run: gem build ci.gemspec -o pkg.gem\n', 'py': '      - run: pip wheel -q --no-deps -w dist .\n', 'rs': '      - run: cargo package --locked --allow-dirty -q\n'}[s.lang]
    if a in t: s.wr('.github/workflows/ci.yml', t.replace(a, '')); return 'workflow without build'
def m_action(s, R): s.wr('.github/actions/note/action.yml', NOTE.replace('one', 'two')); return 'note=two'
def m_lang_version(s, R):
    f, v = {'npm': ('.node-version', '20.20.2'), 'py': ('.python-version', '3.13')}.get(s.lang, (0, 0))
    if f: s.wr(f, v + '\n'); return v
def m_gitignore(s, R): s.wr('.gitignore', '*.log\n'); return 'outputs not ignored'
def m_none(s, R): s.wr('NOTES.md', f'{R.random()}\n'); return 'docs only'
NOFIT = {'go': ('drop_manifest', 'lock_url', 'no_install', 'lang_version'), 'rs': ('lock_url', 'no_install', 'dep_removed', 'lang_version'), 'py': ('lock_url', 'lock_integrity', 'lock_out_of_sync'), 'rb': ('lock_url', 'lock_integrity', 'lock_out_of_sync', 'lang_version')}
MUT = {k[2:]: v for k, v in list(globals().items()) if k.startswith('m_')}


def srcs(s):
    r = {'npm': lambda f: f in json.loads(s.rd('ci/api.json')), 'py': lambda f: f.startswith(s.rd('ci/pkg').strip()) and f.endswith('.py'), 'rs': lambda f: f.startswith('src/') and f.endswith('.rs'),
         'go': lambda f: f.endswith('.go') and not f.endswith('_test.go'), 'rb': lambda f: f.startswith('lib/') and f.endswith('.rb')}[s.lang]
    return [f for f in s.ls() if os.path.exists(f'{s.d}/{f}') and r(f)]
Repo.srcs = srcs


class Walk:
    CFG = {'reuse': 'reuse: [npm-ci, duplicate-legs]\ntask_cache:\n  - job: ci.yml/lint\n    inputs: ["**", "!.lci.yml", "!node_modules/**", "!dist/**", "!build/**", "!bin/**", "!vendor/**", "!target/**", "!**/__pycache__/**", "!*.egg-info/**", "!src/*.egg-info/**"]\n',
           'reuse-iso': 'reuse: [npm-ci, npm-ci-snapshot, duplicate-legs]\nisolate: true\ntask_cache:\n  - job: ci.yml/lint\n    inputs: ["**", "!.lci.yml"]\n'}

    def __init__(s, spec, seed):
        s.r = Repo(spec); s.seed = seed; s.b = f'{ROOT}/w/{s.r.name}-{seed}'; s.v = json.load(open(f'{ROOT}/src/{s.r.name}.json')); s.res = f'{ROOT}/res/{s.r.name}-{seed}.jsonl'
        os.makedirs(ROOT + '/res', exist_ok=True); os.makedirs(s.b, exist_ok=True); s.memo = f'{ROOT}/res/clean-{s.r.name}.json'

    def clone(s, m, sha):
        d = f'{s.b}/{m}/repo-{s.r.name}'; e = env(f'{s.b}/{m}/home', f'{s.b}/{m}/tmp', ROOT + ('/tc-clean' if m == 'clean' else '/tc-walk'))
        if os.path.isdir(d) and not os.path.exists(d + '/.git/HEAD'): rm(f'{s.b}/{m}'); e = env(f'{s.b}/{m}/home', f'{s.b}/{m}/tmp', ROOT + ('/tc-clean' if m == 'clean' else '/tc-walk'))   # half removed
        if not os.path.exists(d): sh(f'git init -q -b main {d} && cd {d} && git remote add origin https://github.com/example/{s.r.name}.git && printf ".lci.yml\\n" >> .git/info/exclude', s.b, e)
        if m in s.CFG: open(d + '/.lci.yml', 'w').write(s.CFG[m])
        r = sh(f'git fetch -q {s.r.d} {sha} && git checkout -q -f -B walk {sha}', d, e, ok=False)
        if r.returncode: raise SystemExit('checkout ' + r.stderr[-500:])
        return d, e

    def lci(s, m, d, e):
        a = {'isolate': ['--isolate'], 'clean': ['--isolate', '--no-cache', '--parallel', '3']}.get(m, [])
        try: r = subprocess.run([LCI, 'run', '--json'] + a, cwd=d, env=e, capture_output=True, text=True, errors='replace', timeout=400)
        except subprocess.TimeoutExpired: return {'_error': 'TIMEOUT'}
        try: j = json.loads(r.stdout)
        except ValueError: return {'_error': (r.stdout + r.stderr)[-300:]}
        s.dur = {}
        if 'result' not in j or not j['result']: return {'_error': json.dumps(j.get('error'))[:300]}
        out = {}; ru = j['result']; out['_ms'] = ru.get('duration_ms')
        for jb in ru['jobs']:
            for l in jb['legs'] or [{'name': jb['key'], 'status': jb['status'], 'index': 0}]:
                p = f"{d}/.git/lci/runs/{l.get('cached_from') or ru['run_id']}/{jb['key']}/{l['index']}"; ms = []
                for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
                    if f.endswith('.log'): ms += [x[x.index('DIFF::'):].strip() for x in open(f'{p}/{f}', errors='replace') if re.match(r'^(\S+Z )?DIFF::', x)]
                out[l['name']] = [l['status'], ms, (l.get('reason') or '') + (' cached' if l.get('cached') else '')]
        out['_dirty'] = sh('git status --porcelain', d, e, ok=False).stdout[:200]; out['_reused'] = len(ru.get('reused') or [])
        out['_warn'] = [str(w)[:160] for w in ru.get('warnings') or []][:6]
        out['_fail'] = {x['leg_name']: [t[:200] for t in x.get('tail') or []][-6:] for x in ru.get('failures') or []}
        return out

    def clean(s, sha):
        tree = s.r.git(f'git rev-parse {sha}^{{tree}}').stdout.strip(); mm = json.load(open(s.memo)) if os.path.exists(s.memo) else {}
        if tree not in mm:
            rm(s.b + '/clean'); os.makedirs(s.b + '/clean'); mm[tree] = s.lci('clean', *s.clone('clean', sha)); json.dump(mm, open(s.memo, 'w')); rm(s.b + '/clean')
        return mm[tree]

    def plan(s, R, n):
        """the steps: (kind, note, version, function that makes the commit)"""
        N = len(s.v); i = N // 2 if s.seed > 1 else 0; q = []; ks = [k for k in MUT if k != 'none' and k not in NOFIT.get(s.r.lang, ())]; R.shuffle(ks); ks = ks * 3; k = 0
        while k < n:
            x = R.random() * (1 if s.seed == 1 else 1.7)   # later seeds: more mutations
            if k == 0: yield 'start', i
            elif x < .22: i = (i + 1) % N; yield 'forward', i
            elif x < .30: i = (i - 1) % N; yield 'back', i
            elif x < .38: i = R.randrange(N); yield 'jump', i
            elif x < .43: yield 'revert', i
            elif x < .48: yield 'merge', (i, R.randrange(N))
            else:
                yield 'mut:' + ks.pop(0), i; i = (i + R.choice([0, 0, 1])) % N
                if s.seed == 1 or R.random() < .3: k += 1; yield 'after', i
            k += 1

    def walk(s, n):
        R = random.Random(s.seed); r = s.r; done = [json.loads(l) for l in open(s.res)] if os.path.exists(s.res) else []
        for k, (kind, i) in enumerate(s.plan(random.Random(s.seed * 7 + 1), n)):
            r.t = 1710000000 + s.seed * 1000000 + k * 1000; note = ''; vi = i[0] if isinstance(i, tuple) else i
            r.git(f'git checkout -q -f --detach {s.v[vi][1]} && git clean -fdxq')
            if kind == 'revert' and vi: r.git(f'git read-tree -u --reset {s.v[vi - 1][1]}'); r.commit('Revert last'); note = 'tree of ' + s.v[vi - 1][0]
            if kind == 'merge':
                o = s.v[i[1]][1]; g = r.git(f'git merge -q --no-ff -X theirs -m Merge {o}', ok=False)
                if g.returncode: r.git(f'git merge --abort; git reset -q --hard', ok=False); r.git(f'git read-tree -u --reset {o}'); r.commit('Merge by hand')
                note = 'with ' + s.v[i[1]][0]
            if kind.startswith('mut:'):
                note = MUT[kind[4:]](r, R)
                if note is None: note = 'does not fit'; kind = 'plain:' + kind[4:]
                else: r.commit(kind)
            sha = r.git('git rev-parse HEAD').stdout.strip()
            if k < len(done): continue
            t = time.time(); rec = {'k': k, 'kind': kind, 'v': s.v[vi][0], 'note': note, 'sha': sha, 'modes': {}}; rec['clean'] = s.clean(sha)
            for m in MODES if r.lang == 'npm' or 'ME_MODES' in os.environ else [m for m in MODES if m != 'reuse']: rec['modes'][m] = s.lci(m, *s.clone(m, sha))
            rec['t'] = round(time.time() - t, 1); open(s.res, 'a').write(json.dumps(rec) + '\n'); print(show(s.r.name, rec), flush=True)
        if not os.environ.get('ME_KEEP'): rm(s.b)   # disk


def diff(c, m):
    """[(job, class, text)]: missed (clean red, mode green), falsered, soft (markers)"""
    o = []
    if '_error' in c or '_error' in m: return [] if ('_error' in c) == ('_error' in m) else [('-', 'error', str(m.get('_error', 'ok'))[:200] + ' / clean: ' + str(c.get('_error', 'ok'))[:200])]
    for j in sorted(set(c) | set(m)):
        if j.startswith('_'): continue
        a, b = c.get(j), m.get(j)
        if not a or not b: o.append((j, 'shape', f'{a} {b}')); continue
        if a[0] != b[0]: o.append((j, 'missed' if a[0] != 'success' and b[0] == 'success' else 'falsered' if a[0] == 'success' else 'other', f'{a[0]}->{b[0]}'))
        elif a[1] != b[1]: o.append((j, 'soft', ' '.join(x for x in a[1] if x not in b[1]) + ' -> ' + ' '.join(x for x in b[1] if x not in a[1])))
    return o


def show(name, rec):
    red = [j for j, x in rec['clean'].items() if not j.startswith('_') and x[0] != 'success']
    return f"{name} {rec['k']} {rec['kind']} v{rec['v']} ({rec['note']}) {rec['t']}s clean-red={red or rec['clean'].get('_error', '-')}" + ''.join(f'\n    {m}: {j}: {c}: {t}' for m, x in rec['modes'].items() for j, c, t in diff(rec['clean'], x))


def report():
    """a job counts as missed when it is red in the clean run and green in the mode; for a mutation only jobs that are green without the mutation count"""
    import collections; C = collections.Counter; T = collections.defaultdict(C); K = collections.defaultdict(C); red = lambda c: {j for j, x in c.items() if not j.startswith('_') and x[0] != 'success'}
    for f in sorted(os.listdir(ROOT + '/res')):
        if not f.endswith('.jsonl'): continue
        name = f.rsplit('-', 1)[0]; lang = f.split('-')[0]; memo = json.load(open(f'{ROOT}/res/clean-{name}.json')); base = {}
        for v, sha in json.load(open(f'{ROOT}/src/{name}.json')): base[v] = memo.get(subprocess.run(['git', '-C', f'{ROOT}/src/{name}', 'rev-parse', sha + '^{tree}'], capture_output=True, text=True).stdout.strip())
        for l in open(f'{ROOT}/res/{f}'):
            r = json.loads(l); c = r['clean']
            if '_error' in c: continue
            mut = r['kind'].startswith('mut:'); b = base.get(r['v']) or {}; new = red(c) - red(b) if mut and b else set()
            for m, x in r['modes'].items():
                t = T[lang, m]; t['steps'] += 1; g = {j for j, y in x.items() if not j.startswith('_') and y[0] == 'success'}; fr = {j for j in red(x) if c.get(j, ['?'])[0] == 'success'}
                if red(c): t['clean red'] += 1; t['a red job is green'] += bool(red(c) & g)
                if new:
                    n = bool(new & g); t['bad edits'] += 1; t['edit missed (a job)'] += n; t['edit missed (run green)'] += not (new - g); K[lang, r['kind'][4:]][m] += n; K[lang, r['kind'][4:]][m + ' n'] += 1
                t['false red'] += bool(fr); t['other values'] += any(k == 'soft' for _, k, _ in diff(c, x)); t['error'] += '_error' in x
    H = ['steps', 'clean red', 'a red job is green', 'bad edits', 'edit missed (a job)', 'edit missed (run green)', 'false red', 'other values', 'error']; ms = ['shared', 'isolate', 'reuse', 'reuse-iso']
    print('| lang | mode | ' + ' | '.join(H) + ' |\n|' + '---|' * (len(H) + 2))
    for k, t in sorted(T.items()): print(f'| {k[0]} | {k[1]} | ' + ' | '.join(str(t[h]) for h in H) + ' |')
    print('\nMissed / tested bad edits\n\n| lang | mutation | ' + ' | '.join(ms) + ' |\n|' + '---|' * (len(ms) + 2))
    for k, t in sorted(K.items()): print(f'| {k[0]} | {k[1]} | ' + ' | '.join(f"{t[m]}/{t[m + ' n']}" if t[m + ' n'] else '-' for m in ms) + ' |')


def recheck():
    """a clean run can fail by chance (network, load): each clean result that an isolated mode does not share is run again; green in one of two runs counts as green"""
    seen = {}
    for f in sorted(x for x in os.listdir(ROOT + '/res') if x.endswith('.jsonl')):
        name, seed = f[:-6].rsplit('-', 1); L = [json.loads(l) for l in open(f'{ROOT}/res/{f}')]; spec = next((x for x in sys.argv[2:] if Repo(x).name == name), None)
        for r in L:
            bad = {j for m in ('isolate', 'reuse-iso') for j, k, _ in diff(r['clean'], r['modes'].get(m, r['clean'])) if k in ('missed', 'falsered', 'other', 'error')}
            if not bad or not spec or r.get('re'): continue
            if r['sha'] not in seen:
                w = Walk(spec, 901); rm(w.b + '/clean'); os.makedirs(w.b + '/clean'); seen[r['sha']] = w.lci('clean', *w.clone('clean', r['sha'])); rm(w.b)
            n = seen[r['sha']]; r['re'] = 1; ch = [j for j in bad if j in n and j != '-' and n[j][0] != r['clean'][j][0]]
            print(f, r['k'], r['kind'], sorted(bad), 'changed by the second run:', ch, flush=True)
            for j in ch: r['clean'][j] = min(n[j], r['clean'][j], key=lambda x: x[0] != 'success')
            mp = f'{ROOT}/res/clean-{name}.json'; mm = json.load(open(mp)); t = subprocess.run(['git', '-C', f'{ROOT}/src/{name}', 'rev-parse', r['sha'] + '^{tree}'], capture_output=True, text=True).stdout.strip(); mm[t] = r['clean']; json.dump(mm, open(mp, 'w'))
        open(f'{ROOT}/res/{f}', 'w').write(''.join(json.dumps(r) + '\n' for r in L))


if __name__ == '__main__':
    if sys.argv[1] == 'recheck': recheck()
    if sys.argv[1] == 'prep': Repo(sys.argv[2]).prep(int(sys.argv[3]) if len(sys.argv) > 3 else 12)
    if sys.argv[1] == 'walk': Walk(sys.argv[2], int(sys.argv[3])).walk(int(sys.argv[4]))
    if sys.argv[1] == 'report': report()
    if sys.argv[1] == 'show':
        for f in sys.argv[2:]:
            for l in open(f): print(show(os.path.basename(f), json.loads(l)))
