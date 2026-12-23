#!/usr/bin/env python3
"""NV: the session driver nv_fuzz.py with an npm workspace repository and `reuse: [npm-ci]` / `[npm-ci-snapshot]` (no network: only workspaces)."""
import os, random, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
F = __import__(os.environ.get('NV_MOD', 'nv_fuzz'))
U = F.U
LIST = '''import os, json
for p, ds, fs in os.walk('.'):
    if '.git' in ds: ds.remove('.git')
    if 'node_modules' not in p: continue
    for f in sorted(fs + [d for d in ds if os.path.islink(p + '/' + d)]):
        q = p + '/' + f
        if '.lci' in f or '/.cache' in p: continue
        print('DIFF::nm:%s=%s' % (q, 'L' + os.readlink(q) if os.path.islink(q) else 'f'))
'''
F.FILES = {
 '.github/workflows/js.yml': 'name: Js\non: push\njobs:\n  root:\n' + U + '''      - run: npm ci
      - run: python3 list.py
      - run: npm test --workspaces --if-present
      - run: ./node_modules/.bin/hello-a && ./node_modules/.bin/b
  sub:
''' + U + '''        with: {fetch-depth: 1}
      - run: npm ci
        working-directory: pkgs/b
      - run: python3 list.py
      - run: node -e "console.log('DIFF::b=' + require('@x/a').v)"
        working-directory: pkgs/b
  prod:
    needs: root
''' + U + '''      - run: npm ci --omit=dev
      - run: python3 list.py
      - run: node pkgs/b/test.js
''',
 'list.py': LIST, 'package.json': '{"name": "root", "private": true, "workspaces": ["pkgs/*"], "scripts": {"x": "true"}}\n',
 'pkgs/a/package.json': '{"name": "@x/a", "version": "1.0.0", "main": "i.js", "bin": {"hello-a": "cli.js"}, "scripts": {"test": "node i.js"}}\n',
 'pkgs/a/i.js': 'exports.v = 1\nconsole.log("DIFF::ia=1")\n', 'pkgs/a/cli.js': '#!/usr/bin/env node\nconsole.log("DIFF::clia=1")\n',
 'pkgs/b/package.json': '{"name": "@x/b", "version": "1.0.0", "main": "i.js", "bin": "cli.js", "dependencies": {"@x/a": "^1.0.0"}, "scripts": {"test": "node test.js"}}\n',
 'pkgs/b/i.js': 'exports.v = require("@x/a").v + 1\n', 'pkgs/b/cli.js': '#!/usr/bin/env node\nconsole.log("DIFF::clib=1")\n', 'pkgs/b/test.js': 'console.log("DIFF::tb=" + require("./i.js").v)\n',
 'pkgs/c/package.json': '{"name": "@x/c", "version": "1.0.0", "devDependencies": {"@x/a": "*"}}\n', 'README.md': 'r\n', '.gitignore': 'node_modules/\n*.log\nsecret.env\n', 'secret.env': 'S=one\n',
 'VERSION': '1\n', '.npmrc': 'fund=false\naudit=false\noffline=true\n'}
F.LINKS, F.MODES = {}, {'pkgs/a/cli.js', 'pkgs/b/cli.js'}
F.CFG = {'plain': '', 'npm': 'reuse: [npm-ci]\n', 'snap': 'isolate: true\nreuse: [npm-ci-snapshot]\n', 'npmiso': 'isolate: true\nreuse: [npm-ci]\n', 'npmdup': 'reuse: [npm-ci, duplicate-legs]\n'}


class S(F.Sess):
    def __init__(s, *a, **k):
        super().__init__(*a, **k)
        s.lock(); s.git('git add -A; git commit -qm lock')

    def lock(s): return F.sh('npm install --package-lock-only --offline --ignore-scripts --no-audit --no-fund', s.d, s.env)

    def op_pj(s, R):
        p = R.choice(['package.json', 'pkgs/a/package.json', 'pkgs/b/package.json', 'pkgs/c/package.json']); q = f'{s.d}/{p}'
        if not os.path.isfile(q): return
        d = json.load(open(q)); k = R.randrange(9)
        if k == 0: d['version'] = R.choice(['1.0.0', '1.1.0', '2.0.0'])
        elif k == 1: d['bin'] = R.choice([{'hello-a': 'cli.js'}, {'hello-b': 'cli.js'}, 'cli.js', {'other': 'i.js'}])
        elif k == 2: d.setdefault('scripts', {})[R.choice(['postinstall', 'prepare', 'preinstall'])] = R.choice(['echo > node_modules/pi', 'true'])
        elif k == 3: [d.get('scripts', {}).pop(x, None) for x in ('postinstall', 'prepare', 'preinstall')]
        elif k == 4: d['dependencies'] = R.choice([{}, {'@x/a': '*'}, {'@x/c': '*'}])
        elif k == 5: d['devDependencies'] = R.choice([{}, {'@x/c': '*'}, {'@x/a': '1.x'}])
        elif k == 6 and p == 'package.json': d['workspaces'] = R.choice([['pkgs/*'], ['pkgs/a', 'pkgs/b'], ['pkgs/b', 'pkgs/a', 'pkgs/c']])
        elif k == 7: d['engines'] = {'node': R.choice(['>=18', '>=99'])}
        elif k == 8: d['name'] = R.choice([d['name'], '@x/z'])
        open(q, 'w').write(json.dumps(d) + '\n')
        if R.random() < .8: s.lock()
        return f'{p} {k}'

    def op_rc(s, R): s.write('.npmrc', 'fund=false\naudit=false\noffline=true\n' + R.choice(['', 'engine-strict=true\n', 'bin-links=false\n', 'install-strategy=nested\n', 'omit=dev\n', 'ignore-scripts=true\n', 'workspaces-update=false\n']))
    def op_nm(s, R): return s.gg(R.choice(['rm -rf node_modules/.bin', 'rm -f node_modules/@x/a', 'npm install --offline --no-audit --no-fund', 'touch node_modules/extra', 'npm ci --offline', 'rm -rf pkgs/b/node_modules', 'npm install --offline --workspace pkgs/b', 'chmod -x node_modules/.bin/hello-a', 'mkdir -p pkgs/b/node_modules/@x; ln -sfn ../../../a pkgs/b/node_modules/@x/a2']))


F.Sess = S
F.EDIT = [p for p in F.FILES if p.endswith('.js')] + ['README.md', 'VERSION']
F.WEIGHT = dict(edit=3, pj=8, rc=3, nm=2, mv=1, mvdir=1, commit=10, undo=3, branch=2, run=12, cfg=1, rerun=1, wt=1)
for k in ('chmod', 'mvdir'):
    pass


def op_chmod(s, R):
    q = s.d + '/' + R.choice(['pkgs/a/cli.js', 'pkgs/b/cli.js'])
    if os.path.isfile(q): os.chmod(q, 0o644 if os.access(q, os.X_OK) else 0o755)


def op_mvdir(s, R):
    a, b = f'{s.d}/pkgs/a', f'{s.d}/pkgs/a_'
    if os.path.isdir(b): a, b = b, a
    if os.path.isdir(a) and not os.path.lexists(b): os.rename(a, b); s.lock()


def op_run(s, R): return s.dorun(R.choice([[]] * 5 + [['--isolate']] * 2 + [['--parallel', '3', '--isolate'], ['--strict'], ['--job', 'sub'], ['--job', 'prod'], ['--no-cache']]))


S.op_chmod, S.op_mvdir, S.op_run = op_chmod, op_mvdir, op_run
if __name__ == '__main__': F.main()
