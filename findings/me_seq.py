#!/usr/bin/env python3
"""ME: hand-written commit sequences, compared like me_walk.py (state kept in shared, isolate, reuse, reuse-iso; clean = new clone and HOME).
Usage: ME_ROOT=... me_seq.py <scenario>...   (me_seq.py list)"""
import json, os, sys
sys.argv, A = [sys.argv[0], ''], sys.argv[1:]
import me_walk as W
CO, NODE = '      - uses: actions/checkout@v5\n', "      - uses: actions/setup-node@v5\n        with: {node-version: '22.24.0'}\n"
def wf(**jobs): return 'name: CI\non: push\njobs:\n' + ''.join(f'  {j}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n{CO}' + ''.join(s if s.startswith('      ') else f'      - run: {s}\n' for s in ss) for j, ss in jobs.items())
Y = '.github/workflows/ci.yml'; P = lambda **k: json.dumps(k) + '\n'; LOCK = '@lock'
MS = {'ms': '2.1.3'}
S = {}
S['wsrename'] = [{Y: wf(t=[NODE, 'npm ci', "node -e \"console.log('DIFF::a='+require('@x/a'))\""]), '.gitignore': 'node_modules\n', 'package.json': P(name='r', private=True, workspaces=['packages/*'], dependencies=MS), 'packages/a/package.json': P(name='@x/a', version='1.0.0', main='i.js'), 'packages/a/i.js': 'module.exports=1\n', LOCK: '.'},
                 {'packages/a/package.json': None, 'packages/a/i.js': None, 'packages/b/package.json': P(name='@x/a', version='1.0.0', main='i.js'), 'packages/b/i.js': 'module.exports=2\n'},   # lock file forgotten
                 {LOCK: '.'}, {'packages/b/package.json': P(name='@x/b', version='1.0.0', main='i.js')}, {LOCK: '.'}]
S['vendored'] = [{Y: wf(t=[NODE, 'npm ci', "node -e \"require('ms');console.log('DIFF::v='+require('own'))\""]), '.gitignore': 'node_modules/*\n!node_modules/own\n', 'package.json': P(name='r', private=True, dependencies=MS), LOCK: '.', 'node_modules/own/index.js': 'module.exports=1\n'},
                 {'node_modules/own/index.js': None, 'a.txt': '1\n'}, {'node_modules/own/index.js': 'module.exports=2\n'}, {'a.txt': '2\n'}]
S['stub'] = [{Y: wf(t=[NODE, 'npm ci', 'cp stub.js node_modules/ms/index.js', "node -e \"console.log('DIFF::ms='+require('ms')('1d'))\""]), 'stub.js': "module.exports=()=>'stub'\n", '.gitignore': 'node_modules\n', 'package.json': P(name='r', private=True, dependencies=MS), LOCK: '.'},
             {Y: wf(t=[NODE, 'npm ci', "node -e \"const v=require('ms')('1d');console.log('DIFF::ms='+v);process.exit(v==='stub'?0:1)\""])}]
S['extra'] = [{Y: wf(t=[NODE, 'npm ci', 'npm install --no-save is-number@7.0.0', "node -e \"console.log('DIFF::n='+require('is-number')(1))\""]), '.gitignore': 'node_modules\n', 'package.json': P(name='r', private=True, dependencies=MS), LOCK: '.'},
              {Y: wf(t=[NODE, 'npm ci', "node -e \"console.log('DIFF::n='+require('is-number')(1))\""])}]
S['npmpath'] = [{Y: wf(t=[NODE, 'npm ci --prefix web', "node -e \"console.log('DIFF::n='+require('./web/node_modules/ms')('1d'))\""]), '.gitignore': 'node_modules\n', 'web/package.json': P(name='web', private=True, dependencies=MS), LOCK: 'web'},
                {'site/package.json': P(name='web', private=True, dependencies=MS), 'site/package-lock.json': '@web/package-lock.json', 'web/package.json': None, 'web/package-lock.json': None}]
S['filedep'] = [{Y: wf(t=[NODE, 'cd app && npm ci', "cd app && node -e \"console.log('DIFF::l='+require('lib'))\""]), '.gitignore': 'node_modules\n', 'lib/package.json': P(name='lib', version='1.0.0', dependencies={'ms': '2.1.3'}), 'lib/index.js': "module.exports=require('ms')('1d')\n", 'app/package.json': P(name='app', private=True, dependencies={'lib': 'file:../lib'}), LOCK: 'app'},
                {'lib/package.json': P(name='lib', version='1.0.0')}, {'lib/package.json': None, 'lib2/index.js': 'module.exports=1\n'}]
S['npmrc'] = [{Y: wf(t=[NODE, 'npm ci', "node -e \"console.log('DIFF::l='+require('ms')('1d'))\""]), '.gitignore': 'node_modules\n', 'package.json': P(name='r', private=True, devDependencies=MS), LOCK: '.'}, {'.npmrc': 'omit=dev\n'}, {'.npmrc': None}, {'.npmrc': 'install-strategy=linked\n'}, {'.npmrc': 'engine-strict=true\n', 'package.json': P(name='r', private=True, devDependencies=MS, engines={'node': '>=99'}), LOCK: '.'}]
S['bins'] = [{Y: wf(t=[NODE, 'npm ci', 'npx --no-install semver 1.2.3-a > o && echo "DIFF::s=$(cat o)"']), '.gitignore': 'node_modules\no\n', 'package.json': P(name='r', private=True, dependencies={'semver': '7.6.0'}), LOCK: '.'}, {'package.json': P(name='r', private=True, dependencies=MS), LOCK: '.'}, {'package.json': P(name='r', private=True, dependencies={'semver': '7.6.3'}), LOCK: '.'}]
S['uvpip'] = [{Y: wf(t=['uv venv -q .venv && uv pip install -q .', "cd / && $GITHUB_WORKSPACE/.venv/bin/python -c 'import pk; print(\"DIFF::v=%s\" % pk.V)'"], s=['uv run -q python -c "import pk; print(\'DIFF::v=%s\' % pk.V)"'], r=['mkdir -p x && cd x && uv run -q --no-project --with "$GITHUB_WORKSPACE" python -c "import pk; print(\'DIFF::v=%s\' % pk.V)"']), '.gitignore': '.venv\nuv.lock\nbuild\n*.egg-info\nx\n', 'pyproject.toml': '[build-system]\nrequires = ["setuptools==75.6.0"]\nbuild-backend = "setuptools.build_meta"\n[project]\nname = "pk"\nversion = "1.0"\n', 'src/pk/__init__.py': 'V = 1\n'}, {'src/pk/__init__.py': 'V = 2\n'}, {'src/pk/__init__.py': 'from .m import V\n', 'src/pk/m.py': 'V = 3\n'}, {'src/pk/m.py': None}]
S['pytool'] = [{Y: wf(t=['uvx -q --from ./tool mytool'], p=['uv tool run -q --from "$GITHUB_WORKSPACE/tool" mytool']), 'tool/pyproject.toml': '[build-system]\nrequires = ["setuptools==75.6.0"]\nbuild-backend = "setuptools.build_meta"\n[project]\nname = "mytool"\nversion = "1.0"\n[project.scripts]\nmytool = "mytool:main"\n', '.gitignore': 'build\n*.egg-info\n', 'tool/mytool.py': 'def main(): print("DIFF::t=1")\n'}, {'tool/mytool.py': 'def main(): print("DIFF::t=2")\n'}, {'tool/mytool.py': 'def main(): raise SystemExit("planted")\n'}]


class R0:
    def __init__(s, n): s.name = 'seq_' + n; s.d = f'{W.ROOT}/w/src-{n}'; s.e = W.env(f'{W.ROOT}/prep-home', f'{W.ROOT}/prep-tmp', W.ROOT + '/tc-clean'); s.t = 1700000000
    git = W.Repo.git; wr = W.Repo.wr; rd = W.Repo.rd; commit = W.Repo.commit


def seq(n):
    r = R0(n); W.rm(r.d); W.rm(f'{W.ROOT}/w/{n}'); os.makedirs(r.d); r.git('git init -q -b main'); w = W.Walk.__new__(W.Walk); w.r = r; w.b = f'{W.ROOT}/w/{n}'; os.makedirs(w.b); w.memo = f'{w.b}/memo.json'
    if n not in ('uvpip', 'pytool') : pass
    for k, c in enumerate(S[n]):
        for f, t in c.items():
            if f == LOCK: W.sh('npm install --package-lock-only --ignore-scripts', f'{r.d}/{t}', r.e)
            elif t is None: os.path.exists(f'{r.d}/{f}') and os.remove(f'{r.d}/{f}')
            else: r.wr(f, r.git(f"git show HEAD:{t[1:]}").stdout if t.startswith('@web/') else t)
        r.git('git add -A; git add -f node_modules/own 2>/dev/null; true'); r.git(f'git commit -q --allow-empty -m c{k}'); sha = r.git('git rev-parse HEAD').stdout.strip()
        rec = {'k': k, 'kind': 'seq', 'v': '', 'note': ' '.join(c)[:90], 't': 0, 'clean': w.clean(sha), 'modes': {m: w.lci(m, *w.clone(m, sha)) for m in W.MODES}}
        print(W.show(n, rec), '\n    clean:', {j: x[:2] for j, x in rec['clean'].items() if not j.startswith('_')}, 'reused', {m: x.get('_reused') for m, x in rec['modes'].items()}, flush=True)


for n in A: print('\n'.join(S)) if n == 'list' else seq(n)
