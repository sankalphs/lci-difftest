#!/usr/bin/env python3
"""Fixtures of round lw: the e2e workflows and README examples of the official actions, with `uses: ./` replaced by the published action.
Usage: LW_ACT=<folder with bare clones <action>.git> lw_gen.py <set>..."""
import io, json, os, shutil, subprocess, sys, tarfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACT = os.environ.get('LW_ACT', '')


def q(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str) and '\n' in v:
        return '|\n' + ''.join('            ' + x + '\n' for x in v.strip('\n').split('\n'))[:-1]
    return json.dumps(v, ensure_ascii=False)


def act(id_, uses, w=None, env=None, coe=True, cond='always()', probe=True):
    s = f'      - id: {id_}\n        uses: {uses}\n'
    if cond:
        s += f'        if: {cond}\n'
    if coe:
        s += '        continue-on-error: true\n'
    if env:
        s += '        env:\n' + ''.join(f'          {k}: {q(v)}\n' for k, v in env.items())
    if w:
        s += '        with:\n' + ''.join(f'          {k}: {q(v)}\n' for k, v in w.items())
    if probe:
        s += (f'      - name: p {id_}\n        if: always()\n        shell: bash\n        env:\n          O: ${{{{ toJSON(steps.{id_}.outputs) }}}}\n'
              f'          C: ${{{{ steps.{id_}.outcome }}}}\n        run: bash "$RUNNER_TEMP/p.sh" {id_}\n')
    return s


def run(script, name=None, env=None, cond='always()', coe=False, wd=None, shell='bash'):
    s = f'      - name: {json.dumps(name or script.strip().splitlines()[0][:60], ensure_ascii=False)}\n'
    if cond:
        s += f'        if: {cond}\n'
    if coe:
        s += '        continue-on-error: true\n'
    if shell:
        s += f'        shell: {shell}\n'
    if wd:
        s += f'        working-directory: {wd}\n'
    if env:
        s += '        env:\n' + ''.join(f'          {k}: {q(v)}\n' for k, v in env.items())
    return s + '        run: |\n' + ''.join('          ' + l + '\n' if l else '\n' for l in script.strip('\n').split('\n'))


def job(id_, steps, extra='', checkout=True, on='ubuntu-latest'):
    first = ('      - uses: actions/checkout@v7\n' if checkout else '') + '      - name: boot\n        run: cp ci/p.sh "$RUNNER_TEMP/p.sh"\n'
    return f'  {id_}:\n    runs-on: {on}\n    timeout-minutes: 8\n{extra}    steps:\n' + (first if checkout is not None else '') + ''.join(steps)


def fixture(name, jobs, files=None, src=(), head='', cfg=None):
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    os.makedirs(os.path.join(d, 'ci'))
    shutil.copy(os.path.join(ROOT, 'findings', 'lw_tools', 'p.sh'), os.path.join(d, 'ci', 'p.sh'))
    for repo, tag, paths in src:  # test data of the action, from its tag
        b = subprocess.run(['git', '-C', os.path.join(ACT, repo + '.git'), 'archive', tag] + list(paths), check=True, capture_output=True).stdout
        tarfile.open(fileobj=io.BytesIO(b)).extractall(d, filter='data')
    for p, t in (files or {}).items():
        os.makedirs(os.path.dirname(os.path.join(d, p)) or d, exist_ok=True)
        open(os.path.join(d, p), 'w', encoding='utf-8').write(t)
    open(os.path.join(d, '.github', 'workflows', 'ci.yml'), 'w', encoding='utf-8').write(
        f'name: {name}\non: push\npermissions:\n  contents: read\n{head}jobs:\n' + ''.join(jobs))
    if cfg:
        json.dump(cfg, open(os.path.join(d, 'difftest.json'), 'w'))
    print(name, len(jobs), 'jobs')


NODEV = ('node -v | sed -E "s/^v([0-9]+)[^-]*(-[a-z0-9]+)?.*/DIFF::%s.node=\\1\\2/"')
PKG = json.dumps({'name': 'lw', 'version': '1.0.0', 'private': True, 'scripts': {'test': 'node -e "console.log(1)"'}, 'dependencies': {'is-odd': '3.0.1'}}, indent=2) + '\n'


def node():
    N = 'actions/setup-node@v7'
    npm = 'npm ci --no-audit --no-fund && npm test'
    V = lambda i: run(NODEV % i, 'v ' + i)
    pm = {'package-manager-cache': False}
    j = []
    j.append(job('local-cache', [act('a', N, {'node-version': '${{ matrix.v }}'}), V('a'), run('bash __tests__/verify-node.sh "${{ matrix.v }}" SKIP')],
                 '    strategy:\n      fail-fast: false\n      matrix:\n        v: [22, 24, 26]\n'))
    j.append(job('lts', [act('a', N, {'node-version': 'lts/*', 'check-latest': True}), V('a'), act('b', N, {'node-version': 'lts/-1', 'check-latest': True}), V('b'),
                         act('c', N, {'node-version': 'lts/jod'}), V('c')]))
    j.append(job('canary', [act('a', N, {'node-version': '26-v8-canary'}), V('a')]))
    j.append(job('nightly', [act('a', N, {'node-version': '26-nightly'}), V('a')]))
    j.append(job('rc', [act('a', N, {'node-version': '24.0.0-rc.4'}), V('a'), run('node -v | sed "s/^/DIFF::full=/"')]))
    j.append(job('alpha', [act('a', N, {'node-version': '27', 'allow-alpha': True, **pm}), V('a'), act('b', N, {'node-version': '27.0.0', 'allow-alpha': True}), V('b')]))
    j.append(job('noalpha', [act('a', N, {'node-version': '27', **pm}), V('a')]))
    fl = []
    for i, f in enumerate(['.nvmrc', '.tool-versions', '.tool-versions-node', 'package.json', 'mise.toml', 'package-volta.json', 'package-volta-extends.json', 'package-dev-engines.json']):
        fl += [act(f'f{i}', N, {'node-version-file': '__tests__/data/' + f}), run((NODEV % f'f{i}') + '\nnode -v | sed "s/^/DIFF::f%d.v=/; s/v24\\.[1-9].*/v24.x/; s/v26.*/v26.x/"' % i, f'v f{i}')]
    j.append(job('files', fl))
    j.append(job('dist', [act('a', N, {'node-version': 21}), V('a')]))
    j.append(job('old', [act('a', N, {'node-version': '0.12.18'}), run('node -v | sed "s/^/DIFF::v=/"\nbash __tests__/verify-node.sh 0.12.18 SKIP_NPM')]))
    j.append(job('aliases', [x for a in ('current', 'latest', 'node', '*') for i in [{'current': 'cur', 'latest': 'lat', 'node': 'nod', '*': 'star'}[a]]
                             for x in (act(i, N, {'node-version': a}), run(f'w=$(curl -fsSL https://nodejs.org/dist/index.json | jq -r "first(.[]|select(.version|test(\\"-\\")|not)|.version)")\n[ "$(node -v)" = "$w" ] && echo DIFF::{i}.newest=yes || echo DIFF::{i}.newest=no', 'newest ' + i))]))
    j.append(job('npmcache', [act('a', N, {'node-version': 24, 'cache': 'npm'}), run(npm), act('b', N, {'node-version': 24, 'cache': 'npm', 'cache-dependency-path': 'subdir/package-lock.json'}),
                              act('c', N, {'node-version': 24, 'cache': 'npm', 'cache-dependency-path': '**/package-lock.json'}),
                              act('d', N, {'node-version': 24, 'cache': 'npm', 'cache-dependency-path': 'server/app/package-lock.json\nfrontend/app/package-lock.json'})]))
    j.append(job('autocache', [run('jq ".packageManager=\\"npm@11.0.0\\"" package.json > x && mv x package.json'), act('a', N, {'node-version': 24}), run(npm),
                               act('b', N, {'node-version': 24, 'package-manager-cache': False}),
                               run('jq "del(.packageManager)|.devEngines.packageManager={name:\\"npm\\",onFail:\\"error\\"}" package.json > x && mv x package.json'), act('c', N, {'node-version': 24}),
                               act('d', N, {'node-version': 24, 'package-manager-cache': 'TRUE'}), act('e', N, {'node-version': 24, 'package-manager-cache': 'no'}),
                               act('v6', 'actions/setup-node@v6', {'node-version': 24}), act('v5', 'actions/setup-node@v5', {'node-version': 24}), act('v4', 'actions/setup-node@v4', {'node-version': 24})]))
    j.append(job('restoreonly', [act('a', N, {'node-version': '24', **pm}), run('echo "ARCH=$(echo \'${{ runner.arch }}\' | tr \'[:upper:]\' \'[:lower:]\')" >> $GITHUB_ENV'),
                                 '      - id: cp\n        shell: bash\n        run: echo "path=$(npm config get cache)" >> $GITHUB_OUTPUT\n',
                                 act('r', 'actions/cache/restore@v6', {'path': '${{ steps.cp.outputs.path }}', 'key': "lw-${{ github.run_id }}-node-cache-${{ runner.os }}-${{ env.ARCH }}-npm-${{ hashFiles('**/package-lock.json') }}"}), run(npm)]))
    reg = 'cat "$NPM_CONFIG_USERCONFIG" | sed "s/^/DIFF::%s.rc$((++n))=/" ; i=0; while IFS= read -r l || [ -n "$l" ]; do i=$((i+1)); echo "DIFF::%s.l$i=$l"; done < "${NPM_CONFIG_USERCONFIG:-/dev/null}"; echo "DIFF::%s.token=${NODE_AUTH_TOKEN-unset}"; echo "DIFF::%s.reg=$(npm config get registry)"; echo "DIFF::%s.user=${NPM_CONFIG_USERCONFIG/#$RUNNER_TEMP/<temp>}"'
    R = lambda i: run(reg.split(' ; ')[1] % ((i,) * 4), 'reg ' + i)
    j.append(job('registry', [act('a', N, {'node-version': '24.x', 'registry-url': 'https://registry.npmjs.org', **pm}), R('a'),
                              act('b', N, {'registry-url': 'https://npm.pkg.github.com', **pm}), R('b'),
                              act('c', N, {'registry-url': 'https://npm.pkg.github.com', 'scope': '@My-Org', **pm}, env={'NODE_AUTH_TOKEN': 'dummy-value'}), R('c'), run(npm)]))
    j.append(job('registry6', [act('a', 'actions/setup-node@v6', {'node-version': '24.x', 'registry-url': 'https://registry.npmjs.org', **pm}), R('a'),
                               act('b', 'actions/setup-node@v4', {'node-version': '24.x', 'registry-url': 'https://registry.npmjs.org', 'always-auth': True}), R('b')]))
    j.append(job('archs', [act('a', N, {'node-version': 24, 'architecture': 'x64'}), V('a'), act('b', N, {'architecture': 'x64'}), act('c', N, {'node-version': 24, 'architecture': 'sparc'}),
                           act('d', N, {'node-version': 24, 'token': ''}), act('e', N, {'node-version': 24, 'mirror': 'https://nodejs.org', 'mirror-token': ''}), V('e'),
                           act('f', N, {'node-version': 99}), act('g', N, {'node-version': 24, 'cache': 'bower'}), act('h', N, {'node-version-file': 'no.txt'}),
                           act('i', N, {'node-version': 24, 'node-version-file': '.nvmrc'}), act('k', N, {})]))
    j.append(job('matcher', [act('a', N, {'node-version': 24, **pm}), run('echo "src/x.ts(3,5): error TS2322: Type string is not assignable."\necho "$GITHUB_WORKSPACE/a.js: line 4, col 2, Error - bad thing (no-bad)"', 'tsc'),
                             run('echo "DIFF::path=$(command -v node | sed -E "s#$RUNNER_TOOL_CACHE#<tc>#; s#[0-9]+\\.[0-9]+\\.[0-9]+#V#")"\necho "DIFF::npm=$(npm -v | cut -d. -f1)"\necho "DIFF::corepack=$(command -v corepack >/dev/null && echo yes || echo no)"')]))
    for v in (3, 4, 5, 6):
        A = f'actions/setup-node@v{v}'
        j.append(job(f'v{v}', [act('a', A, {'node-version': 24, 'cache': 'npm'}), act('b', A, {'node-version-file': '__tests__/data/mise.toml'}), run('node -v | sed "s/^/DIFF::b.v=/"'),
                               act('c', A, {'node-version-file': '__tests__/data/package-volta-extends.json'}), V('c'), act('d', A, {'node-version-file': '__tests__/data/package-dev-engines.json'}, coe=True), V('d'),
                               act('e', A, {'node-version': 'lts/*'}), V('e')]))
    lock = subprocess.run(['cat', os.path.join(os.environ['LW_ACT'], 'npm-lock.json')], capture_output=True, text=True).stdout
    fixture('lw-node', j, {'package.json': PKG, 'package-lock.json': lock, 'subdir/package-lock.json': lock, 'server/app/package-lock.json': lock, 'frontend/app/package-lock.json': lock.replace('"lw"', '"fe"'), '.nvmrc': '22\n'},
            [('setup-node', 'v7', ['__tests__/data/.nvmrc', '__tests__/data/.tool-versions', '__tests__/data/.tool-versions-node', '__tests__/data/package.json', '__tests__/data/mise.toml',
                                   '__tests__/data/package-volta.json', '__tests__/data/package-volta-extends.json', '__tests__/data/package-dev-engines.json', '__tests__/verify-node.sh'])])



LS = 'cd "%s" 2>/dev/null && find . -mindepth 1 \\( -type f -o -type l -o -type d -empty \\) | LC_ALL=C sort | while read -r f; do echo "DIFF::%s.f$((++i))=$f $([ -L "$f" ] && echo link || { [ -f "$f" ] && stat -c "%%a %%s" "$f" || echo dir; })"; done; true'


def ls(d, i):
    return run(LS % (d.replace('~', '$HOME'), i), 'ls ' + i)


def art():
    U, D, M = 'actions/upload-artifact@v7', 'actions/download-artifact@v8', 'actions/upload-artifact/merge@v7'
    mk = run('''mkdir -p path/to/dir-1 path/to/dir-2 path/to/dir-3 symlink
echo "Lorem ipsum dolor sit amet" > path/to/dir-1/file1.txt
echo "Hello world from file #2" > path/to/dir-2/file2.txt
echo "three" > path/to/dir-3/file3.txt; echo "md" > path/to/dir-3/keep.md
echo "Hello from a symlinked file" > symlink/original.txt
ln -s $(pwd)/symlink/original.txt symlink/abs.txt
ln -s original.txt symlink/rel.txt''', 'files')
    j = []
    for uv, dv in ((7, 8), (6, 7), (5, 6), (4, 4)):
        A, B, s = f'actions/upload-artifact@v{uv}', f'actions/download-artifact@v{dv}', f'-{uv}'
        st = [mk, act('u1', A, {'name': 'Artifact-A' + s, 'path': 'path/to/dir-1/file1.txt'}), act('u2', A, {'name': 'Artifact-Wildcard' + s, 'path': 'path/**/dir*/'}),
              act('u3', A, {'name': 'Multi-Path-Artifact' + s, 'path': 'path/to/dir-1/*\npath/to/dir-[23]/*\n!path/to/dir-3/*.txt'}),
              act('u4', A, {'name': 'Symlinked-Artifact' + s, 'path': 'symlink/abs.txt\nsymlink/rel.txt'}),
              act('d1', B, {'name': 'Artifact-A' + s, 'path': 'some/new/path'}), ls('some/new/path', 'd1'), act('d2', B, {'name': 'Artifact-Wildcard' + s, 'path': 'some/other/path'}), ls('some/other/path', 'd2'),
              act('d3', B, {'name': 'Multi-Path-Artifact' + s, 'path': 'multi/artifact'}), ls('multi/artifact', 'd3'), act('d4', B, {'name': 'Symlinked-Artifact' + s, 'path': 'from/symlink'}), ls('from/symlink', 'd4'),
              run('echo "This file has changed" > path/to/dir-1/file1.txt', 'alter'), act('u5', A, {'name': 'Artifact-A' + s, 'path': 'path/to/dir-1/file1.txt'}),
              act('u6', A, {'name': 'Artifact-A' + s, 'path': 'path/to/dir-1/file1.txt', 'overwrite': True}), act('d6', B, {'name': 'Artifact-A' + s, 'path': 'overwrite/some/new/path'}),
              run('echo "DIFF::d6.text=$(cat overwrite/some/new/path/file1.txt)"'), act('d7', B, {'name': 'Artifact-A' + s, 'path': '~/some/path/with/a/tilde'}), ls('~/some/path/with/a/tilde', 'd7'),
              act('d8', B, {'pattern': 'Artifact-*' + s, 'path': 'single/directory', 'merge-multiple': True}), ls('single/directory', 'd8'),
              act('d9', B, {'pattern': '*' + s, 'path': 'all'}), ls('all', 'd9'), act('d10', B, {'artifact-ids': '${{ steps.u6.outputs.artifact-id }}', 'path': 'byid'}), ls('byid', 'd10'),
              act('d11', B, {'artifact-ids': '${{ steps.u6.outputs.artifact-id }},${{ steps.u3.outputs.artifact-id }}', 'path': 'byids'}), ls('byids', 'd11'),
              act('d12', B, {'name': 'nope' + s, 'path': 'x'})]
        j.append(job(f'e2e{uv}', st))
    j.append(job('direct', [run('echo -n "direct file upload content" > direct-upload.txt; printf "<!DOCTYPE html><html></html>" > report.html; printf "{\\"a\\":1}\\n" > r.json'),
                            act('u1', U, {'name': 'Direct-File', 'path': 'direct-upload.txt', 'archive': False}), act('d1', D, {'name': 'direct-upload.txt', 'path': 'direct-download'}), ls('direct-download', 'd1'),
                            act('d1b', D, {'name': 'Direct-File', 'path': 'xx'}), act('u2', U, {'name': 'test-report', 'path': 'report.html', 'archive': False}), act('d2', D, {'name': 'report.html'}), ls('.', 'none') if 0 else '',
                            act('u3', U, {'path': 'direct-upload.txt\nr.json', 'archive': False}), act('u4', U, {'path': 'no-such', 'archive': False}), act('u5', U, {'path': 'ci/', 'archive': False}),
                            act('u6', U, {'path': 'r.*', 'archive': False}), act('d6', D, {'name': 'r.json', 'path': 'raw', 'skip-decompress': True}), ls('raw', 'd6'),
                            act('d7', 'actions/download-artifact@v4', {'name': 'r.json', 'path': 'old'}), ls('old', 'd7'), act('d8', 'actions/download-artifact@v7', {'name': 'r.json', 'path': 'old7'}), ls('old7', 'd8'),
                            act('m1', M, {'name': 'merged-direct', 'pattern': 'r*.*'}), act('d9', D, {'name': 'merged-direct', 'path': 'md'}), ls('md', 'd9')]))
    cjk = ['土', '中文测试', 'テスト', '東京タワー', '테스트', '서울시']
    j.append(job('raw', [mk, act('u1', U, {'name': 'zraw-A', 'path': 'path/to/dir-1'}), act('d1', D, {'name': 'zraw-A', 'path': 'skip', 'skip-decompress': True}), run('ls skip | sed "s/^/DIFF::skip=/"', coe=True),
                         act('u2', 'actions/upload-artifact@v4', {'name': 'zreport.txt-1.json', 'path': 'path/to/dir-3/keep.md'}), act('d2', D, {'name': 'zreport.txt-1.json', 'path': 'ext', 'skip-decompress': True}), run('ls ext | sed "s/^/DIFF::ext=/"', coe=True)]))
    j.append(job('dm', [mk, act('u1', U, {'name': 'yraw-A', 'path': 'path/to/dir-1'}), act('d4', D, {'name': 'yraw-A', 'path': 'dm', 'digest-mismatch': 'ignore'}), act('d5', D, {'name': 'yraw-A', 'path': 'dm2', 'digest-mismatch': 'nope'}), act('d6', D, {'name': 'yraw-A', 'path': 'dm3', 'digest-mismatch': 'warn'}),
                        act('d7', D, {'name': 'yraw-A', 'path': 'dm4', 'skip-decompress': False}), act('d8', D, {'name': 'yraw-A', 'path': 'dm5', 'skip-decompress': 'maybe'}), act('d9', D, {'name': 'yraw-A', 'path': 'dm6', 'merge-multiple': 'maybe'}), act('u2', U, {'name': 'yb', 'path': 'path/to/dir-1', 'archive': 'maybe'}),
                        act('u3', U, {'name': 'yc', 'path': 'path/to/dir-1', 'compression-level': 'x'}), act('u4', U, {'name': 'yd', 'path': 'path/to/dir-1', 'compression-level': 12}), act('u5', U, {'name': 'ye', 'path': 'path/to/dir-1', 'retention-days': 'x'}), act('u6', U, {'name': 'yf', 'path': 'path/to/dir-1', 'if-no-files-found': 'boo'}), act('u7', U, {'name': 'yg'}),
                        act('d10', D, {'artifact-ids': 'abc'}), act('d11', D, {'artifact-ids': '1', 'name': 'yraw-A'}), act('d12', D, {'pattern': 'zz-none', 'path': 'zz'}), act('d13', D, {'name': 'yraw-A', 'repository': 'sankalphs/lci-difftest'})]))
    j.append(job('cjk', [run('mkdir cjk; ' + '; '.join(f'echo "Content for {c}" > "cjk/file-{c}.txt"' for c in cjk), 'cjk')]
                 + [x for i, c in enumerate(cjk) for x in (act(f'c{i}', U, {'path': f'cjk/file-{c}.txt', 'archive': False}), act(f'e{i}', D, {'name': f'file-{c}.txt', 'path': f'cjk-download/{c}'}), ls(f'cjk-download/{c}', f'e{i}'))]))
    j.append(job('readme', [run('mkdir -p path/to/artifact path/.hid w; echo hello > path/to/artifact/world.txt; echo h > path/.hid/x; echo e > path/.env; echo s > path/to/run.sh; chmod +x path/to/run.sh; head -c 200000 /dev/urandom > w/r.bin; ln -s nowhere w/dead', 'files'),
                            act('a', U, {'name': 'my-artifact', 'path': '${{ github.workspace }}/path/to/artifact/world.txt'}), act('b', U, {'name': 'my-dir', 'path': 'path/'}), act('c', U, {'name': 'my-hid', 'path': 'path/', 'include-hidden-files': True}),
                            act('d', U, {'name': 'my-glob', 'path': 'path/**/[abc]rtifac?/*'}), act('e', U, {'name': 'my-many', 'path': 'path/to/artifact/\npath/.env\n!path/**/*.sh'}), act('f', U, {'name': 'nf', 'path': 'nope/', 'if-no-files-found': 'warn'}),
                            act('g', U, {'name': 'nf', 'path': 'nope/', 'if-no-files-found': 'error'}), act('h', U, {'name': 'nf', 'path': 'nope/', 'if-no-files-found': 'ignore'}), act('i', U, {'name': 'c0', 'path': 'w/r.bin', 'compression-level': 0}),
                            act('k', U, {'name': 'c9', 'path': 'w/r.bin', 'compression-level': 9, 'retention-days': 5}), act('l', U, {'name': 'ret', 'path': 'w/r.bin', 'retention-days': 400}), act('m', U, {'name': 'dead', 'path': 'w/'}),
                            act('n', U, {'path': 'path/to/artifact/world.txt'}), act('o', U, {'name': 'my-artifact', 'path': 'path/to/artifact/world.txt'}), act('q', U, {'name': 'a/b', 'path': 'path/'}), act('r', U, {'name': 'tilde', 'path': '~/nothere/*'}),
                            run('mkdir -p ~/lwh; echo x > ~/lwh/f.txt; tar -cvf perm.tar path/to/run.sh', 'home'), act('s', U, {'name': 'tilde2', 'path': '~/lwh/f.txt\nperm.tar'}),
                            act('zd', D, {'path': 'dl', 'pattern': 'my-*'}), ls('dl', 'zd'), act('ze', D, {'name': 'tilde2', 'path': 'dl2'}), run('find dl2 -type f | sed -E "s#(home/).*(/lwh)#\\1..\\2#; s#(root|tmp)/.*/lwh#home/../lwh#" | sort | tr "\\n" " " | sed "s/^/DIFF::ze.ls=/"'),
                            act('zf', D, {'name': 'artifact'}), run('ls world.txt && echo DIFF::zf.here=yes')]))
    j.append(job('mk', [run('mkdir o; echo ${{ matrix.v }} > o/file.txt; echo same > o/same.txt'), act('u', U, {'name': 'mm-${{ matrix.v }}', 'path': 'o/'})], '    strategy:\n      matrix:\n        v: [one, two]\n'))
    j.append(job('merge', [act('m1', M, {'pattern': 'mm-*'}), act('d1', D, {'name': 'merged-artifacts', 'path': 'm1'}), run('ls m1 | sort | tr "\\n" " " | sed "s/^/DIFF::m1.ls=/"'),
                           act('m2', M, {'name': 'sep', 'pattern': 'mm-*', 'separate-directories': True}), act('d2', D, {'name': 'sep', 'path': 'm2'}), ls('m2', 'd2'),
                           act('m3', M, {'name': 'none', 'pattern': 'zz-*'}), act('m4', M, {'name': 'sep', 'pattern': 'mm-*'}), act('m5', M, {'name': 'del', 'pattern': 'mm-*', 'delete-merged': True, 'retention-days': 1, 'compression-level': 9}),
                           act('d5', D, {'pattern': 'mm-*', 'path': 'm5'}), act('m6', 'actions/upload-artifact/merge@v4', {'name': 'again', 'pattern': '{sep,del}'}), act('d6', D, {'name': 'again', 'path': 'm6'}), run('ls m6 | sort | tr "\\n" " " | sed "s/^/DIFF::m6.ls=/"')], '    needs: mk\n'))
    fixture('lw-art', j)


def cache():
    C, R, S = 'actions/cache@v6', 'actions/cache/restore@v6', 'actions/cache/save@v6'
    K = 'lw-${{ github.run_id }}-'
    T = "--e2e--"
    paths = 'test-cache\n~/test-cache'
    j = []
    for v in (6, 5, 4, 3):
        A = f'actions/cache@v{v}'
        w = {'key': f'{K}test{v}-${{{{ runner.os }}}}', 'path': paths}
        j.append(job(f'save{v}', [run('bash __tests__/create-cache-files.sh ${{ runner.os }} test-cache\nbash __tests__/create-cache-files.sh ${{ runner.os }} ~/test-cache', 'create'), act('a', A, w)]))
        j.append(job(f'restore{v}', [act('l', A, {**w, 'lookup-only': True}), run('test -e test-cache && echo DIFF::l.files=yes || echo DIFF::l.files=no'), act('a', A, w),
                                     run('bash __tests__/verify-cache-files.sh ${{ runner.os }} test-cache\nbash __tests__/verify-cache-files.sh ${{ runner.os }} ~/test-cache', 'verify')], f'    needs: save{v}\n'))
    j.append(job('primes', [act('p', C, {'path': 'prime-numbers', 'key': K + 'primes'}), run('mkdir -p prime-numbers numbers; echo 2 3 5 > prime-numbers/l; echo 1 2 3 > numbers/l', cond="steps.p.outputs.cache-hit != 'true'"),
                            act('r', R, {'path': 'path/to/dependencies\nsome/other/dependencies', 'key': K + 'ros-primes'}), run('mkdir -p path/to/dependencies some/other/dependencies; echo a > path/to/dependencies/a; echo b > some/other/dependencies/b'),
                            act('s', S, {'path': 'path/to/dependencies\nsome/other/dependencies', 'key': '${{ steps.r.outputs.cache-primary-key }}'}), act('s2', S, {'path': 'path/to/dependencies\nsome/other/dependencies', 'key': '${{ steps.r.outputs.cache-primary-key }}'}),
                            act('n', C, {'path': 'numbers', 'key': K + 'primes'}), act('w', S, {'path': 'numbers', 'key': K + 'win', 'enableCrossOsArchive': True, 'upload-chunk-size': 1048576})]))
    j.append(job('primes2', [act('p', C, {'path': 'prime-numbers', 'key': K + 'primes'}), run('cat prime-numbers/l | sed "s/^/DIFF::p.l=/"'), act('r', R, {'path': 'path/to/dependencies\nsome/other/dependencies', 'key': K + 'ros-primes'}), run('cat path/to/dependencies/a some/other/dependencies/b | tr "\\n" " " | sed "s/^/DIFF::r.l=/"'),
                             act('r2', R, {'path': 'path/to/dependencies', 'key': K + 'ros-primes'}), act('r3', R, {'path': 'some/other/dependencies\npath/to/dependencies', 'key': K + 'ros-primes'}), act('x', C, {'path': 'numbers', 'key': K + 'win'}), act('y', C, {'path': 'numbers', 'key': K + 'win', 'enableCrossOsArchive': True}),
                             act('rk', C, {'path': 'prime-numbers', 'key': K + 'prim-new', 'restore-keys': K + 'nix\n' + K + 'pri'}), act('f', R, {'path': 'q', 'key': K + 'zz', 'fail-on-cache-miss': True}), act('f2', C, {'path': 'q', 'key': K + 'zz', 'fail-on-cache-miss': True, 'restore-keys': K + 'pri'}),
                             act('lo', R, {'path': 'prime-numbers', 'key': K + 'new', 'restore-keys': K + 'pri', 'lookup-only': True}), act('sa', C, {'path': 'numbers', 'key': K + 'always', 'save-always': True}),
                             act('nohit', C, {'path': 'nohere', 'key': K + 'nothing'}), run('echo "DIFF::empty=[${{ steps.nohit.outputs.cache-hit }}]"'), act('c1', C, {'path': 'a', 'key': 'has,comma'}), act('c2', C, {'path': 'a', 'key': 'x' * 513}), act('c3', C, {'path': 'a'}), act('c4', C, {'key': 'k'}),
                             act('ss', S, {'path': 'does/not/exist', 'key': K + 'nopath'}), act('sg', S, {'path': '**/l\n!prime-numbers/l', 'key': K + 'glob'}), act('rg', R, {'path': '**/l\n!prime-numbers/l', 'key': K + 'glob'})], '    needs: primes\n'))
    j.append(job('always', [run('mkdir numbers; echo z > numbers/z'), act('a', C, {'path': 'numbers', 'key': K + 'fail'}), run('exit 1', 'break')]))
    j.append(job('always2', [act('a', C, {'path': 'numbers', 'key': K + 'fail', 'lookup-only': True})], '    needs: always\n    if: always()\n'))
    j.append(job('nuget', [run('mkdir -p ~/.nuget/packages/unwanted ~/.nuget/packages/ok; echo 1 > ~/.nuget/packages/ok/f; echo 2 > ~/.nuget/packages/unwanted/f; echo 1 > ~/.nuget/packages/x.txt'),
                           act('a', S, {'path': '~/.nuget/packages\n!~/.nuget/packages/unwanted', 'key': K + "nuget-${{ hashFiles('**/packages.lock.json') }}"}), act('a2', S, {'path': '~/.nuget/packages/*\n!~/.nuget/packages/unwanted', 'key': K + 'nug2'}), run('mv ~/.nuget ~/nuget-1'),
                           act('b', R, {'path': '~/.nuget/packages\n!~/.nuget/packages/unwanted', 'key': K + 'nuget-x', 'restore-keys': K + 'nuget-'}), run('(cd ~/.nuget/packages && find . -type f | sort | tr "\\n" " ") | sed "s/^/DIFF::b.ls=/"; mv ~/.nuget ~/nuget-2'),
                           act('c', R, {'path': '~/.nuget/packages/*\n!~/.nuget/packages/unwanted', 'key': K + 'nug2'}), run('(cd ~/.nuget/packages && find . -type f | sort | tr "\\n" " ") | sed "s/^/DIFF::c.ls=/"')]))
    fixture('lw-cache', j, src=[('cache', 'v6', ['__tests__/create-cache-files.sh', '__tests__/verify-cache-files.sh'])])


def co():
    A = 'actions/checkout@v7'
    F = 'if [ -d "%s/.git" ]; then cd "%s"; echo "DIFF::%s.log=$(git log --oneline | wc -l)"; echo "DIFF::%s.br=$(git status -sb | head -1)"; echo "DIFF::%s.top=$(ls -A | sort | tr "\\n" " ")"; echo "DIFF::%s.sparse=$(git config --local --get core.sparseCheckout)/$(git config --local --get core.sparseCheckoutCone)/$(git config --local --get extensions.worktreeConfig)"; echo "DIFF::%s.cred=$(git config --includes --get-regexp "http.*extraheader" | wc -l)"; echo "DIFF::%s.url=$(git config --get remote.origin.url)"; echo "DIFF::%s.cfg=$(git config --local --name-only --list | sort -u | sed "s/includeif.gitdir:.*/includeif/" | uniq | tr "\\n" " ")"; else echo DIFF::%s.git=no; fi'
    I = lambda d, i: run(F % ((d, d) + (i,) * 8), 'info ' + i)
    j = []
    for v in (7, 6, 5, 4, 3):
        B = f'actions/checkout@v{v}'
        j.append(job(f'e2e{v}', [act('a', B, {'path': 'basic'}), I('basic', 'a'), run('echo hello >> basic/basic-file.txt; echo hello >> basic/new-file.txt; git -C basic status --porcelain | sort | tr "\\n" "~" | sed "s/^/DIFF::dirty=/"'),
                                 act('b', B, {'path': 'basic'}), run('git -C basic status --porcelain | wc -l | sed "s/^/DIFF::b.dirty=/"'), run('echo x > basic/new2; echo hello >> basic/basic-file.txt'), act('c', B, {'path': 'basic', 'clean': False}),
                                 run('git -C basic status --porcelain | sort | tr "\\n" "~" | sed "s/^/DIFF::c.dirty=/"'), act('f', B, {'filter': 'blob:none', 'path': 'fetch-filter'}), I('fetch-filter', 'f'), act('t', B, {'path': 'fetch-tags-test', 'fetch-tags': True}),
                                 act('s', B, {'sparse-checkout': '__test__\n.github\ndist', 'path': 'sparse-checkout'}), I('sparse-checkout', 's'), run('bash __test__/verify-sparse-checkout.sh', 'verify sparse'),
                                 act('s2', B, {'path': 'sparse-checkout'}), I('sparse-checkout', 's2'), run('ls -l sparse-checkout/src/x.txt'), act('n', B, {'sparse-checkout': '/__test__/\n/.github/\n/dist/', 'sparse-checkout-cone-mode': False, 'path': 'sparse-checkout-non-cone-mode'}),
                                 I('sparse-checkout-non-cone-mode', 'n'), run('bash __test__/verify-sparse-checkout-non-cone-mode.sh', 'verify noncone'), act('w', B, {'path': 'worktree-test'}), run('bash __test__/verify-worktree.sh worktree-test worktree-branch', 'worktree')]))
    j.append(job('readme', [act('a', A, {'sparse-checkout': '.', 'path': 'a'}), I('a', 'a'), act('b', A, {'sparse-checkout': '.github\nsrc', 'path': 'b'}), I('b', 'b'), act('c', A, {'sparse-checkout': 'README.md', 'sparse-checkout-cone-mode': False, 'path': 'c'}), I('c', 'c'),
                            act('d', A, {'ref': '${{ github.ref_name }}', 'path': 'd'}), I('d', 'd'), act('e', A, {'fetch-depth': 2, 'path': 'e'}), I('e', 'e'), run('cd e && git checkout HEAD^ 2>&1 | tail -1 | sed "s/^/DIFF::e.co=/"'),
                            act('f', A, {'ref': '${{ github.sha }}', 'path': 'f', 'persist-credentials': False, 'show-progress': False, 'set-safe-directory': False}), I('f', 'f'), act('g', A, {'path': '../out'}), act('h', A, {'ref': 'nope-branch', 'path': 'h'}),
                            act('i', A, {'path': 'i', 'fetch-depth': 'x'}), I('i', 'i'), act('k', A, {'path': 'k', 'ssh-strict': False, 'ssh-user': 'git', 'ssh-known-hosts': '', 'github-server-url': 'https://github.com', 'allow-unsafe-pr-checkout': True}), I('k', 'k'),
                            act('l', A, {'path': 'l', 'lfs': True}), I('l', 'l'), act('m', A, {'path': 'm', 'submodules': 'recursive'}), I('m', 'm')]))
    j.append(job('root', [act('a', A), I('.', 'a'), run('git fetch --no-tags --depth=1 origin +refs/heads/main:refs/remotes/origin/main && echo DIFF::fetch=ok'),
                          run('git config --global --get-all safe.directory | sed "s#$GITHUB_WORKSPACE#<ws>#" | sort -u | tr "\\n" " " | sed "s/^/DIFF::safe=/"')], checkout=None))
    j.append(job('push', [act('a', A), run('date > generated.txt; git config user.name "github-actions[bot]"; git config user.email "x@example.invalid"; git add .; git commit -qm generated && echo "DIFF::push.ahead=$(git status -sb | head -1)"')], checkout=None))
    fixture('lw-co', j, {'basic-file.txt': 'basic\n', 'src/x.txt': 'x\n', 'src/deep/y.txt': 'y\n', 'dist/d.js': '1\n', 'README.md': '# lw\n', 'other/z': 'z\n'},
            src=[('checkout', 'v7', ['__test__/verify-sparse-checkout.sh', '__test__/verify-sparse-checkout-non-cone-mode.sh', '__test__/verify-worktree.sh'])])


def ghs():
    j = []
    for v in (9, 8, 7, 6):
        A = f'actions/github-script@v{v}'
        E = 'const endpoint = github.request.endpoint\nreturn endpoint({url: "/graphql"}).headers.accept'
        U = "const endpoint = github.request.endpoint\nreturn endpoint({}).headers['user-agent'].replace(/ .*/, '')"
        L = 'const log = github.log\nreturn {\n  runnerDebugMode: core.isDebug(),\n  debug: log.debug === console.debug,\n  info: log.info === console.info\n}'
        X = 'const endpoint = github.request.endpoint\nreturn endpoint({%s}).url'
        s = [act('ret', A, {'script': "return core.getInput('input-value')", 'result-encoding': 'string', 'input-value': 'output'}), act('req', A, {'script': "return require('./package.json').name", 'result-encoding': 'string'}),
             act('npm', A, {'script': "return require('lwmod/package.json').name + require('lwmod').x", 'result-encoding': 'string'}), act('p0', A, {'script': E, 'result-encoding': 'string'}), act('p1', A, {'previews': 'foo', 'script': E, 'result-encoding': 'string'}),
             act('p2', A, {'previews': 'foo,bar,baz', 'script': E, 'result-encoding': 'string'}), act('u0', A, {'script': U, 'result-encoding': 'string'}), act('u1', A, {'user-agent': 'foobar', 'script': U, 'result-encoding': 'string'}), act('u2', A, {'user-agent': '', 'script': U, 'result-encoding': 'string'}),
             act('d0', A, {'script': L}), act('d1', A, {'debug': True, 'script': L}), act('d2', A, {'debug': False, 'script': L}), act('b0', A, {'script': X % '', 'result-encoding': 'string'}), act('b1', A, {'script': X % 'url: "/graphql"', 'result-encoding': 'string'}),
             act('b2', A, {'base-url': 'https://my.example.invalid/api/v3', 'script': X % '', 'result-encoding': 'string'}), act('b3', A, {'base-url': 'https://my.example.invalid/api/v3', 'script': X % 'url: "/graphql"', 'result-encoding': 'string'}),
             act('title', A, {'script': 'const title = process.env.TITLE;\nif (title.startsWith("octocat")) {\n  console.log("DIFF::title=yes")\n} else {\n  console.error("DIFF::title=no")\n}'}, env={'TITLE': 'octocat $(x) `y`'}),
             act('file', A, {'script': "const script = require('./path/to/script.js')\nreturn await script({github, context, core})"}, env={'SHA': 'abc'}), act('esm', A, {'script': "const { default: printStuff } = await import('${{ github.workspace }}/src/print-stuff.mjs')\nreturn await printStuff()"}),
             act('exec', A, {'script': "const exitCode = await exec.exec('echo', ['hello'])\nconst {stdout, stderr} = await exec.getExecOutput('echo', ['hello']);\nreturn [exitCode, stdout, stderr]"}), act('glob', A, {'script': "const g = await glob.create('path/**/*.js')\nreturn (await g.glob()).map(f => f.replace(process.env.GITHUB_WORKSPACE, ''))"}),
             act('io', A, {'script': "await io.mkdirP('mk/a/b')\nreturn [typeof io.which, typeof __original_require__, typeof octokit, typeof getOctokit, require('path').basename('a/b')]"}), act('thr', A, {'script': "throw new Error('planted')"}), act('sf', A, {'script': "core.setFailed('failed text')\nreturn 1"}),
             act('enc', A, {'script': 'return 1', 'result-encoding': 'xml'}), act('undef', A, {'script': 'const a = 1'}), act('syn', A, {'script': 'return ('}), act('noin', A, {}), act('ctx', A, {'script': "return [context.eventName, context.repo, context.payload.ref, context.job, context.actor === process.env.GITHUB_ACTOR, context.issue.number, typeof context.runId, context.action, context.serverUrl]"}),
             act('out', A, {'script': "core.setOutput('x', {a: 1}); core.exportVariable('LWX', 'v'); core.addPath('/lwp'); core.summary.addRaw('s').write(); core.notice('n', {title: 't'}); core.warning('w'); return null"}), run('echo "DIFF::lwx=$LWX ${PATH%%:*}"'),
             act('ret4', A, {'retries': 3, 'retry-exempt-status-codes': '400,401', 'script': "return 'ok'"}), act('retbad', A, {'retries': 'x', 'script': "return 'ok'"})]
        j.append(job(f's{v}', s))
    fixture('lw-ghs', j, {'.lci.yml': 'remote_actions: true\n', 'package.json': '{ "name": "@lw/github-script", "private": true }\n', 'path/to/script.js': "module.exports = async ({github, context, core}) => {\n  const {SHA} = process.env\n  core.setOutput('sha', SHA)\n  return typeof github.rest.repos.get\n}\n",
                         'src/print-stuff.mjs': "export default async () => 'stuff'\n", 'lwmod/package.json': '{ "name": "lwmod", "main": "i.js" }\n', 'lwmod/i.js': 'exports.x = 1\n', 'node_modules/lwmod/package.json': '{ "name": "lwmod", "main": "i.js" }\n', 'node_modules/lwmod/i.js': 'exports.x = 1\n'})



def python():
    P = 'actions/setup-python@v7'
    V = lambda i: run(f'python -c "import sys,platform;print(\'DIFF::{i}.py=%s.%s %s %s\'%(sys.version_info[0],sys.version_info[1],platform.python_implementation(),sys.version_info[3]))"', 'v ' + i)
    ENVS = lambda i: run(f'for v in pythonLocation Python_ROOT_DIR Python2_ROOT_DIR Python3_ROOT_DIR PKG_CONFIG_PATH LD_LIBRARY_PATH AGENT_TOOLSDIRECTORY PIP_DISABLE_PIP_VERSION_CHECK; do x="${{!v-unset}}"; echo "DIFF::{i}.env.$v=$(echo "$x" | sed -E "s#$RUNNER_TOOL_CACHE#<tc>#g; s#/opt/hostedtoolcache#<tc>#g; s#(3\\.[0-9]+)\\.[0-9]+#\\1.V#g")"; done', 'env ' + i)
    chk = lambda i: run(f"bash __tests__/check-python-path.sh '${{{{ steps.{i}.outputs.python-path }}}}'", 'check ' + i)
    j = []
    j.append(job('basic', [act('a', P, {'python-version': '3.12'}), V('a'), chk('a'), ENVS('a'), run('pip --version | sed -E "s/^pip ([0-9]+).*(python [0-9.]+).*/DIFF::a.pip=\\2/"; command -v pip python3 python3.12 | xargs -n1 basename | tr "\\n" " " | sed "s/^/DIFF::a.bins=/"'),
                           act('b', P, {'python-version': '3.13', 'update-environment': False}), V('b'), ENVS('b'), act('c', P, {'python-version': '3.13\n3.12'}), V('c'), run('for p in python3.12 python3.13; do command -v $p >/dev/null && echo "DIFF::c.$p=yes"; done')]))
    f = {'pv': ('.python-version', '3.12'), 'tv': ('.tool-versions', 'python 3.12'), 'pp': ('pyproject.toml', '[project]\nrequires-python = "3.12"'), 'po': ('pyproject.toml', '[tool.poetry.dependencies]\npython = "3.12"'), 'pf': ('Pipfile', '[requires]\npython_version = "3.12"'),
         'pc': ('.python-version', '# comment\n3.12\n3.13'), 'pd': ('.python-version-default', '3.12'), 'pq': ('pyproject.toml', '[project]\nrequires-python = ">=3.12,<3.13"'), 'pg': ('pyproject.toml', '[project]\nrequires-python = "~=3.12.0"')}
    st = []
    for k, (n, t) in f.items():
        st += [run(f"cat > {n} <<'X'\n{t}\nX", 'w ' + k), act(k, P, {'python-version-file': n}), V(k)]
    st += [act('nofile', P, {'python-version-file': 'nofile'}), act('both', P, {'python-version-file': '.python-version', 'python-version': '3.12'}), run('mv .python-version keep-pv; mv pyproject.toml keep-pp', 'gone'), act('none', P), run('echo 3.12 > .python-version'), act('dflt', P), V('dflt')]
    j.append(job('files', st))
    j.append(job('forms', [act('a', P, {'python-version': '3.12 - 3.13'}), V('a'), act('b', P, {'python-version': '3.13-dev'}), V('b'), act('c', P, {'python-version': '3.12', 'allow-prereleases': True, 'check-latest': True}), V('c'), act('d', P, {'python-version': '3.99'}), act('e', P, {'python-version': '3.99', 'allow-prereleases': True}),
                           act('f', P, {'python-version': '3.x'}), act('g', P, {'python-version': '~3.12.0-0'}), V('g'), act('h', P, {'python-version': '3.12', 'architecture': 'x32'}), act('i', P, {'python-version': '3.12', 'architecture': 'x64'}), act('k', P, {'python-version': 'x3.12'}), act('l', P, {'python-version': '3.9'})]))
    j.append(job('ft', [act('a', P, {'python-version': '3.13t'}), run('python -c "import sys;print(\'DIFF::a.gil=\',sys._is_gil_enabled())"'), act('b', P, {'python-version': '3.13', 'freethreaded': True}), run('python -c "import sys;print(\'DIFF::b.gil=\',sys._is_gil_enabled())"\npython __tests__/verify-freethreaded.py && echo DIFF::vft=ok'), chk('b')]))
    j.append(job('pypy', [act('a', P, {'python-version': 'pypy3.11-v7.3.x'}), V('a'), run('pypy3.11 --version | head -1 | cut -c1-8 | sed "s/^/DIFF::a.bin=/"'), act('g', P, {'python-version': 'graalpy-24.2'}), V('g')]))
    j.append(job('cache', [act('a', P, {'python-version': '3.12', 'cache': 'pip', 'cache-dependency-path': '__tests__/data/requirements.txt'}), act('b', P, {'python-version': '3.12', 'cache': 'pip', 'cache-dependency-path': 'none/*.txt'}), act('c', P, {'python-version': '3.12', 'cache': 'conda'}),
                           act('d', P, {'python-version': '3.12', 'cache': 'pip'}), act('e', P, {'python-version': '3.12', 'cache': 'poetry'}), run('mkdir em; mv __tests__ em/; true')]))
    j.append(job('pip', [act('a', P, {'python-version': '3.12', 'pip-version': '24.0'}), run('pip --version | cut -d" " -f2 | sed "s/^/DIFF::a.pip=/"'), act('b', 'actions/setup-python@v6.1.0', {'python-version': '3.12', 'pip-install': 'six==1.16.0'}), run('python -c "import six;print(\'DIFF::b.six=\'+six.__version__)"'),
                         act('c', P, {'python-version': '3.12', 'mirror': 'https://raw.githubusercontent.com/actions/python-versions/main', 'mirror-token': ''}), act('d', P, {'python-version': '3.12', 'token': ''}), act('e', P, {'python-version': '3.12', 'pip-version': '1.2.3.4'}), act('f', P, {'python-version': '3.12', 'pip-version': 'x y'})]))
    j.append(job('matcher', [act('a', P, {'python-version': '3.12'}), run('mkdir -p src; printf "def f():\\n    raise ValueError(\\"planted\\")\\nf()\\n" > src/bad.py; python src/bad.py', 'trace', coe=True)]))
    for v in (4, 5, 6):
        j.append(job(f'v{v}', [act('a', f'actions/setup-python@v{v}', {'python-version': '3.12'}), V('a'), ENVS('a'), run('echo 3.12 > .python-version'), act('b', f'actions/setup-python@v{v}'), act('c', f'actions/setup-python@v{v}', {'python-version': '3.13-dev', 'update-environment': False})]))
    fixture('lw-python', j, {}, [('setup-python', 'v7', ['__tests__/check-python-path.sh', '__tests__/verify-freethreaded.py', '__tests__/data/requirements.txt'])])


def go():
    G = 'actions/setup-go@v7'
    V = lambda i: run(f'go version | sed -E "s/go version go([0-9]+\\.[0-9]+)([a-z]+[0-9]+)?.*/DIFF::{i}.go=\\1\\2/"; echo "DIFF::{i}.goroot=$(go env GOROOT | sed -E "s#$RUNNER_TOOL_CACHE#<tc>#; s#[0-9]+\\.[0-9]+\\.[0-9]+#V#")"; echo "DIFF::{i}.GOTOOLCHAIN=${{GOTOOLCHAIN-unset}} GOROOT=${{GOROOT+set}} GOPATH=${{GOPATH+set}}"; case ":$PATH:" in *":$(go env GOPATH)/bin:"*) echo DIFF::{i}.gobin=yes;; *) echo DIFF::{i}.gobin=no;; esac', 'v ' + i)
    j = [job('forms', [x for i, w in enumerate(['1.26', '1.26.x', '^1.26.1', '~1.26.1', '>=1.26.0 <1.27', 1.26, '1.26.2', '1.25.0-rc.2', '1.25.0rc3', 'stable', 'oldstable', '1.99', 'xx', '1']) for x in (act(f'g{i}', G, {'go-version': w, 'cache': False}), V(f'g{i}'))]),
         job('oldest', [act('a', G, {'go-version': '1.9.7', 'cache': False}), run('go version | cut -d" " -f3 | sed "s/^/DIFF::a.v=/"\nbash __tests__/verify-go.sh 1.9 && echo DIFF::vg=ok')])]
    st = []
    for k, n, t in (('m1', 'go.mod', 'module example.com/m\n\ngo 1.26'), ('m2', 'go.mod', 'module example.com/m\n\ngo 1.26.0\n\ntoolchain go1.26.2'), ('w1', 'go.work', 'go 1.26.1\n\nuse .'), ('v1', '.go-version', '1.26.2'), ('v2', '.go-version', 'go1.26.1'), ('t1', '.tool-versions', 'golang 1.26.2'), ('t2', '.tool-versions', 'go 1.26.1'), ('t3', '.tool-versions', 'nodejs 20\ngolang   1.26.1 1.25.0 # x')):
        st += [run(f"cat > {n} <<'X'\n{t}\nX", 'w ' + k), act(k, G, {'go-version-file': n, 'cache': False}), run(f'GOTOOLCHAIN=local go version | cut -d" " -f3 | sed "s/^/DIFF::{k}.v=/"', 'v ' + k)]
    st += [act('nf', G, {'go-version-file': 'nofile'}), act('both', G, {'go-version-file': '.go-version', 'go-version': '1.26.2', 'cache': False}), act('no', G)]
    j.append(job('files', st))
    j.append(job('inputs', [act('a', G, {'go-version': '1.26.x', 'check-latest': True, 'cache': False}), act('b', G, {'go-version': '1.26.x', 'architecture': 'x64', 'cache': False}), act('c', G, {'go-version': '1.26.x', 'architecture': 'arm64', 'cache': False}), run('file "$(command -v go)" | grep -o "x86-64\\|aarch64" | sed "s/^/DIFF::c.arch=/"'),
                            act('d', G, {'go-version': '1.26.2', 'go-download-base-url': 'https://go.dev/dl', 'cache': False}), act('e', G, {'go-version': '1.26.1', 'go-download-base-url': 'https://dl.example.invalid/go', 'cache': False}), act('f', G, {'go-version': '1.26.x', 'token': '', 'cache': False})]))
    j.append(job('cache', [act('a', G, {'go-version': '1.26.x'}), act('b', G, {'go-version': '1.26.x', 'cache-dependency-path': 'sub/go.sum'}), act('c', G, {'go-version': '1.26.x', 'cache-dependency-path': 'nope/*'}), act('d', G, {'go-version': '1.26.x', 'cache': 'maybe'}), run('cd sub && go build ./... && echo DIFF::build=ok')]))
    j.append(job('matcher', [act('a', G, {'go-version': '1.26.x', 'cache': False}), run('mkdir -p bad && cd bad && printf "module b\\n\\ngo 1.26\\n" > go.mod && printf "package main\\n\\nfunc main() {\\n\\tx := 1\\n}\\n" > main.go && go vet .', 'vet', coe=True)]))
    for v in (4, 5, 6):
        j.append(job(f'v{v}', [act('a', f'actions/setup-go@v{v}', {'go-version': '1.26.2', 'cache': False}), V('a'), run('printf "module m\\n\\ngo 1.26.0\\n\\ntoolchain go1.26.2\\n" > go.mod'), act('b', f'actions/setup-go@v{v}', {'go-version-file': 'go.mod', 'cache': False}), run('GOTOOLCHAIN=local go version | cut -d" " -f3 | sed "s/^/DIFF::b.v=/"')]))
    fixture('lw-go', j, {'sub/go.mod': 'module example.com/sub\n\ngo 1.26\n', 'sub/go.sum': '', 'sub/x.go': 'package sub\n\nvar X = 1\n'}, [('setup-go', 'v7', ['__tests__/verify-go.sh'])])


def java():
    J = 'actions/setup-java@v6'
    T = {'distribution': 'temurin', 'java-version': '21'}
    ENVS = lambda i: run(f'for v in JAVA_HOME JAVA_HOME_8_X64 JAVA_HOME_17_X64 JAVA_HOME_21_X64 MAVEN_ARGS; do x="${{!v-unset}}"; echo "DIFF::{i}.$v=$(echo "$x" | sed -E "s#$RUNNER_TOOL_CACHE#<tc>#g; s#/usr/lib/jvm/.*#<jvm>#; s#/[0-9][^/]*/x64#/V/x64#")"; done; echo "DIFF::{i}.java=$(java -version 2>&1 | grep -v Picked | head -1 | sed -E "s/[^\\"]*\\"([0-9]+(\\.[0-9])?).*/\\1/")"; [ "$(readlink -f "$(command -v java)")" = "$(readlink -f "$JAVA_HOME/bin/java")" ] && echo DIFF::{i}.same=yes || echo DIFF::{i}.same=no', 'env ' + i)
    CAT = lambda i, p: run(f'n=0; while IFS= read -r l || [ -n "$l" ]; do n=$((n+1)); printf "DIFF::{i}.l%02d=%s\\n" $n "$(echo "$l" | sed -E "s#$RUNNER_TOOL_CACHE#<tc>#g; s#/usr/lib/jvm/[^<]*#<jvm>#; s#/[0-9][^/<]*/x64#/V/x64#; s#<jdkHome>.*(</jdkHome>)#<jdkHome>..\\1#")"; done < "{p}"', 'cat ' + i, coe=True)
    FK = run('mkdir -p $RUNNER_TEMP/m2; echo Fake_XML > $RUNNER_TEMP/m2/settings.xml', 'fake')
    T = {**T, 'settings-path': '${{ runner.temp }}/m2'}
    PUB = {**T, 'server-id': 'maven', 'server-username-env-var': 'MAVEN_USERNAME', 'server-password-env-var': 'MAVEN_CENTRAL_TOKEN', 'gpg-passphrase-env-var': 'MAVEN_GPG_PASSPHRASE'}
    O = {**T, 'server-id': 'maven', 'server-username': 'MAVEN_USERNAME', 'server-password': 'MAVEN_CENTRAL_TOKEN', 'gpg-passphrase': 'MAVEN_GPG_PASSPHRASE'}
    j = []
    j.append(job('pub', [act('a', J, PUB), CAT('a', '$RUNNER_TEMP/m2/settings.xml'), CAT('at', '$RUNNER_TEMP/m2/toolchains.xml'), FK, act('b', J, {**PUB, 'overwrite-settings': False}), CAT('b', '$RUNNER_TEMP/m2/settings.xml'), act('c', J, PUB), run('grep -c maven $RUNNER_TEMP/m2/settings.xml | sed "s/^/DIFF::c.n=/"'),
                         act('d', J, {**PUB, 'settings-path': '${{ runner.temp }}/cust'}), CAT('d', '$RUNNER_TEMP/cust/settings.xml'), act('e', J, O), CAT('e', '$RUNNER_TEMP/m2/settings.xml'), act('f', J, {**PUB, 'server-username': 'OTHER_NAME'}), CAT('f', '$RUNNER_TEMP/m2/settings.xml')]))
    j.append(job('pubhome', [act('a', J, {'distribution': 'temurin', 'java-version': '21', 'server-id': 'maven'}), run('test -f ~/.m2/settings.xml && echo DIFF::a.file=yes || echo DIFF::a.file=no')]))
    j.append(job('mirrors', [act('a', J, {**T, 'settings-path': '${{ runner.temp }}/mm', 'mvn-server-credentials': 'private:PRIVATE_USERNAME:PRIVATE_TOKEN', 'mvn-mirrors': 'private:https://mirror.example.invalid/maven:${{ matrix.m }}'}), CAT('a', '$RUNNER_TEMP/mm/settings.xml')], '    strategy:\n      matrix:\n        m: ["*", "external:*"]\n'))
    j.append(job('repos', [x for i, w in {'dep': {'mvn-repositories': 'private:https://repo.example.invalid/maven:false'}, 'plug': {'mvn-plugin-repositories': 'private:https://repo.example.invalid/maven:false'},
                                          'both': {'mvn-repositories': 'private:https://repo.example.invalid/maven:false\nb:https://b.example.invalid/m:true', 'mvn-plugin-repositories': 'private:https://repo.example.invalid/maven:false'}}.items()
                           for x in (act(i, J, {**T, 'settings-path': '${{ runner.temp }}/' + i, 'mvn-server-credentials': 'private:PRIVATE_USERNAME:PRIVATE_TOKEN', **w, 'mvn-repositories-include-central': False}), CAT(i, f'$RUNNER_TEMP/{i}/settings.xml'))]
                          + [act('last', J, {**T, 'settings-path': '${{ runner.temp }}/last', 'mvn-repositories': 'private:https://repo.example.invalid/maven:false', 'mvn-repositories-prioritize-central': False}), CAT('last', '$RUNNER_TEMP/last/settings.xml'),
                             act('orig', J, {**T, 'settings-path': '${{ runner.temp }}/orig', 'mvn-server-credentials': 'private:PRIVATE_USERNAME:PRIVATE_TOKEN\nother:U2:P2', 'mvn-server-repository-origins': 'private:https://repo.example.invalid'}), CAT('orig', '$RUNNER_TEMP/orig/settings.xml'),
                             act('bad1', J, {**T, 'mvn-repositories': 'private'}), act('bad2', J, {**T, 'mvn-mirrors': 'm:repo.example.invalid:*'}), act('bad3', J, {**T, 'mvn-server-credentials': 'a:b'}), act('bad4', J, {**T, 'mvn-server-repository-origins': 'zz:https://x.example.invalid'}), act('bad5', J, {**T, 'mvn-repositories': 'p:https://x.example.invalid:maybe'})]))
    j.append(job('vers', [act('a', J, {**T, 'check-latest': True}), ENVS('a'), act('b', J, {'distribution': 'temurin', 'java-version': '8\n17\n21', 'settings-path': '${{ runner.temp }}/m2'}), ENVS('b'), CAT('bt', '$RUNNER_TEMP/m2/toolchains.xml'), act('c', J, {'distribution': 'temurin', 'java-version': '17', 'set-default': False}), ENVS('c'),
                          run('java -version 2>&1 | tail -1 >/dev/null; bash __tests__/verify-java.sh 21 "${{ steps.b.outputs.path }}" && echo DIFF::vj=ok'), act('d', J, {'distribution': 'temurin', 'java-version': '21', 'java-package': 'jre'}), act('e', J, {'distribution': 'temurin', 'java-version': '21', 'architecture': 'arm64'}),
                          act('f', J, {'distribution': 'temurin', 'java-version': '99'}), act('g', J, {'distribution': 'adopt', 'java-version': '17'}), act('h', J, {'distribution': 'nope', 'java-version': '17'}), act('i', J, {'java-version': '17'}), act('k', J, {'distribution': 'temurin'}), act('l', J, {'distribution': 'temurin', 'java-version': 'latest'}),
                          act('m', J, {**T, 'architecture': 'amd64'}), act('n', J, {**T, 'java-package': 'jdk+zz'})]))
    st = []
    for k, n, t in (('f1', '.java-version', '17'), ('f2', '.tool-versions', 'java temurin-17.0.10+7'), ('f3', '.sdkmanrc', 'java=17.0.10-tem'), ('f4', '.sdkmanrc', '# x\njava=17.0.10-tem'), ('f5', '.java-version', 'temurin-17.0.10'), ('f6', '.tool-versions', 'java 17')):
        w = {'java-version-file': n}
        if k not in ('f3',):
            w['distribution'] = 'temurin'
        st += [run(f"cat > {n} <<'X'\n{t}\nX", 'w ' + k), act(k, J, w)]
    st += [act('nf', J, {'java-version-file': 'nofile', 'distribution': 'temurin'}), act('both', J, {'java-version-file': '.java-version', 'java-version': '21', 'distribution': 'temurin'})]
    j.append(job('files', st))
    j.append(job('inputs', [act('a', J, {**T, 'mvn-toolchain-id': 'myid', 'mvn-toolchain-vendor': 'myvendor'}), CAT('a', '$RUNNER_TEMP/m2/toolchains.xml'), act('b', J, {**T, 'java-version': '17\n21', 'mvn-toolchain-id': 'only-one'}), act('c', J, {**T, 'show-download-progress': True}), ENVS('c'),
                            act('d', J, {**T, 'problem-matcher': True}), run("printf 'src/A.java:3: error: cannot find symbol\\n  x;\\n  ^\\n'", 'javac'), act('e', J, {**T, 'force-download': True, 'verify-signature': True}), act('f', J, {**T, 'verify-signature-public-key': 'nokey', 'force-download': True, 'verify-signature': True}), act('g', J, {**T, 'gpg-private-key': 'nokey'}),
                            act('h', J, {**T, 'check-latest': 'maybe'}), act('i', J, {**T, 'set-default': 'maybe'}), act('jj', J, {'distribution': 'jdkfile', 'java-version': '21', 'jdk-file': 'no.tar.gz'}), act('k', J, {'distribution': 'jdkfile', 'java-version': '21'}), act('l', J, {**T, 'token': '', 'job-status': 'success'})]))
    j.append(job('nomatch', [act('d', J, T), run("printf 'src/A.java:3: error: cannot find symbol\\n  x;\\n  ^\\n'", 'javac')]))
    j.append(job('csave', [act('a', J, {**T, 'cache': 'maven'}), run('mkdir -p ~/.m2/repository/x ~/.m2/wrapper/dists/e2e; echo 1 > ~/.m2/repository/x/f; echo p > ~/.m2/wrapper/dists/e2e/payload; bash __tests__/check-dir.sh ~/.m2/repository && echo DIFF::cd=ok'), act('b', J, {**T, 'cache': 'maven', 'cache-dependency-path': '__tests__/cache/maven/pom.xml', 'cache-path': 'mycache', 'cache-read-only': True}),
                           act('c', J, {**T, 'cache': 'gradle', 'cache-dependency-path': '__tests__/cache/gradle1/*.gradle*'}), act('d', J, {**T, 'cache': 'ant'}), act('e', J, {**T, 'cache': 'sbt'}), act('f', J, {**T, 'cache': 'gradle', 'cache-dependency-path': 'none/*'}), act('g', J, {**T, 'cache': 'maven', 'cache-jdk': False})]))
    for v in (3, 4, 5):
        A = f'actions/setup-java@v{v}'
        j.append(job(f'v{v}', [act('a', A, O), CAT('a', '$RUNNER_TEMP/m2/settings.xml'), ENVS('a'), CAT('at', '$RUNNER_TEMP/m2/toolchains.xml'), run("cat > .sdkmanrc <<'X'\njava=17.0.10-tem\nX\necho 17 > .java-version"), act('b', A, {'java-version-file': '.java-version', 'distribution': 'temurin'}), act('c', A, {'java-version-file': '.sdkmanrc'}),
                               run("printf 'src/A.java:3: error: cannot find symbol\\n  x;\\n  ^\\n'", 'javac'), act('d', A, {**T, 'cache': 'gradle'})]))
    fixture('lw-java', j, {}, [('setup-java', 'v6', ['__tests__/check-dir.sh', '__tests__/verify-java.sh', '__tests__/cache/gradle1', '__tests__/cache/maven', '__tests__/cache/sbt'])])


def dotnet():
    N = 'actions/setup-dotnet@v6'
    V = lambda i: run(f'echo "DIFF::{i}.cur=$(dotnet --version 2>&1 | head -1 | sed -E "s/([0-9]+\\.[0-9]+\\.[0-9])[0-9]{{2}}(-[a-z]+)?.*/\\1xx\\2/")"; dotnet --list-sdks | cut -d. -f1,2 | sort -u | tr "\\n" " " | sed "s/^/DIFF::{i}.sdks=/"; echo; echo "DIFF::{i}.root=${{DOTNET_ROOT+set}} tel=${{DOTNET_CLI_TELEMETRY_OPTOUT-unset}} nologo=${{DOTNET_NOLOGO-unset}} ml=${{DOTNET_MULTILEVEL_LOOKUP-unset}}"', 'v ' + i)
    GJ = lambda t: run(f"mkdir -p sub; cat > sub/global.json <<'X'\n{t}\nX", 'gj')
    X = lambda i, w, env=None: [act(i, N, w, env=env), V(i)]
    j = [job('multi', X('a', {'dotnet-version': '8.0.416\n8.0.x\n9.0.308\n10.0.101'})), job('source', X('a', {'dotnet-version': '10.0.101', 'source-url': 'https://api.nuget.org/v3/index.json'}, {'NUGET_AUTH_TOKEN': 'NOTATOKEN'}) + [run('f=$(ls ../nuget.config ../NuGet.config nuget.config 2>/dev/null | head -1); echo "DIFF::a.cfg=${f:-none}"; [ -z "$f" ] || grep -c NOTATOKEN "$f"')]),
         job('forms', X('a', {'dotnet-version': '9.0'}) + X('b', {'dotnet-version': '10.0.1xx'}) + X('c', {'dotnet-version': '9.0.*'}) + X('d', {'dotnet-version': '10'}) + X('e', {'dotnet-version': '10.0.X'}) + X('f', {'dotnet-version': '7'}) + X('g', {'dotnet-version': 'abc'}) + X('h', {'dotnet-version': '99.0.x'}) + X('i', {}) + X('k', {'dotnet-version': 'latest'})),
         job('pre', X('a', {'dotnet-version': '10.0.100-preview.7.25380.108'})), job('chan', X('a', {'dotnet-version': 'latest', 'dotnet-channel': 'LTS'}) + X('b', {'dotnet-version': 'latest', 'dotnet-channel': 'A.B'}) + X('c', {'dotnet-version': '9.0.x', 'dotnet-channel': 'STS'})),
         job('gj', [GJ('{"sdk":{"version": "9.0.308"}}')] + X('a', {'dotnet-version': '10.0', 'global-json-file': './sub/global.json'}) + [GJ('{"sdk":{"version": "8.0.100","rollForward": "latestMajor"}}')] + X('b', {'global-json-file': './sub/global.json'})
             + [GJ('{"sdk":{"version": "10.0.100","rollForward": "latestFeature"}}')] + X('c', {'global-json-file': './sub/global.json'}) + [GJ('{"sdk":{"version": "10.0.100","rollForward": "latestPatch"}}')] + X('d', {'global-json-file': './sub/global.json'})
             + [GJ('/* should support comments */ {"sdk":{"version": "10.0.101"}} // should support comments')] + X('e', {'global-json-file': './sub/global.json'}) + X('f', {'global-json-file': 'none.json'}) + [run('cp sub/global.json .')] + X('g', None)),
         job('major', [GJ('{"sdk":{"version": "8.0.100","rollForward": "latestMajor"}}')] + X('b', {'global-json-file': './sub/global.json'})),
         job('inputs', X('a', {'dotnet-version': '10.0', 'dotnet-quality': 'preview'}) + X('b', {'dotnet-version': '10.0', 'dotnet-quality': 'bad'}) + X('c', {'dotnet-version': '10.0', 'skip-lts-prepass': True}) + X('d', {'dotnet-version': '10.0.x', 'check-latest': False}) + X('e', {'dotnet-version': '10.0.x', 'architecture': 'x64'})
             + X('f', {'dotnet-version': '10.0.x', 'architecture': 'bad'}) + X('g', {'dotnet-version': '10.0.x', 'workloads': 'wasm-tools-none'}) + X('h', {'dotnet-version': '10.0.x', 'owner': 'someone', 'config-file': 'nuget.config'})),
         job('runtime', X('a', {'dotnet-runtime': '8.0.11'})),
         job('cache', [run('cp __tests__/e2e-test-csproj/packages.lock.json .')] + X('a', {'dotnet-version': '10.0', 'cache': True}) + X('b', {'dotnet-version': '10.0', 'cache': True, 'cache-dependency-path': 'none/*'}) + X('c', {'dotnet-version': '10.0', 'cache': True, 'cache-dependency-path': '__tests__/e2e-test-csproj/packages.lock.json'})),
         job('dir', X('a', {'dotnet-version': '10.0.x'}) + [run('command -v dotnet | sed "s#$HOME#<home>#; s#$GITHUB_WORKSPACE#<ws>#; s/^/DIFF::a.where=/"')], '    env:\n      DOTNET_INSTALL_DIR: my/dotnet\n'),
         job('matcher', X('a', {'dotnet-version': '10.0'}) + [run('echo "src/A.cs(3,5): error CS0103: The name x does not exist [/w/a.csproj]"; echo "src/A.cs(4,5): warning CS0168: unused [/w/a.csproj]"', 'csc')])]
    for v in (3, 4, 5):
        j.append(job(f'v{v}', [act('a', f'actions/setup-dotnet@v{v}', {'dotnet-version': '10.0.x'}), V('a'), GJ('{"sdk":{"version": "10.0.100","rollForward": "latestFeature"}}'), act('b', f'actions/setup-dotnet@v{v}', {'global-json-file': 'sub/global.json'}), act('c', f'actions/setup-dotnet@v{v}', {'dotnet-version': '10.0.x', 'architecture': 'x64', 'workloads': 'none'})]))
    fixture('lw-dotnet', j, {}, [('setup-dotnet', 'v6', ['__tests__/e2e-test-csproj/packages.lock.json'])])


SETS = {'python': python, 'go': go, 'java': java, 'dotnet': dotnet, 'node': node, 'art': art, 'cache': cache, 'co': co, 'ghs': ghs}
if __name__ == '__main__':
    for s in sys.argv[1:]:
        SETS[s]()
