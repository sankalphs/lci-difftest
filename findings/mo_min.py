#!/usr/bin/env python3
"""Minimal fixtures of child mo: python3 findings/mo_min.py  -> fixtures/mo-min-*"""
import os, yaml
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures')
CO = {'uses': 'actions/checkout@v5'}
def st(id, uses, **w):
    s = {'id': id, 'uses': uses, 'continue-on-error': True}
    if w: s['with'] = {k.replace('_', '-'): v for k, v in w.items()}
    return s
def sh(*lines): return {'if': 'always()', 'run': '\n'.join(lines)}
def oc(*ids): return sh(*[f'echo "DIFF::{i}=${{{{ steps.{i}.outcome }}}}"' for i in ids])
def fx(name, text, jobs, files=None):
    d = os.path.join(ROOT, 'mo-min-' + name)
    os.makedirs(d + '/.github/workflows', exist_ok=True)
    wf = {'name': name, 'on': 'push', 'permissions': {'contents': 'read', 'actions': 'read'}, 'jobs': {}}
    for k, v in jobs.items():
        j = {'runs-on': 'ubuntu-latest', 'timeout-minutes': 5}
        if isinstance(v, tuple): j.update(v[1]); v = v[0]
        j['steps'] = v; wf['jobs'][k] = j
    s = yaml.safe_dump(wf, sort_keys=False, width=1000).replace("'on':", 'on:').replace("on: push", "on: push")
    open(d + '/.github/workflows/ci.yml', 'w').write(s)
    open(d + '/README.md', 'w').write(f'# mo-min-{name}\n\n{text}\n')
    for f, t in (files or {}).items():
        p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(t)
TK = '${{ github.token }}'
mk = sh('mkdir -p data/.dot; echo a > data/a.txt; echo h > data/.hidden; echo d > data/.dot/f.txt')

fx('dlrepo', 'download-artifact with github-token and an empty run-id or repository.', {'d%d' % v: [
    mk, {'uses': 'actions/upload-artifact@v4', 'with': {'name': f'dl{v}', 'path': 'data'}}, sh('sleep 5'),
    st('emptyrun', f'actions/download-artifact@v{v}', name=f'dl{v}', path='o1', github_token=TK, run_id="${{ inputs.run_id }}"),
    st('emptyrepo', f'actions/download-artifact@v{v}', name=f'dl{v}', path='o2', github_token=TK, repository="${{ inputs.repository }}"),
    st('notoken', f'actions/download-artifact@v{v}', name=f'dl{v}', path='o3', run_id=""),
    st('full', f'actions/download-artifact@v{v}', name=f'dl{v}', path='o4', github_token=TK, run_id="${{ github.run_id }}"),
    oc('emptyrun', 'emptyrepo', 'notoken', 'full'), sh('echo "DIFF::files=$(ls -d o?/* 2>/dev/null | tr "\\n" " ")"')] for v in (4, 8)})

def cj(v):
    r = f'actions/cache/restore@{v}'
    return [mk, st('miss', r, path='data', key='mo-nokey-${{ github.run_id }}', fail_on_cache_miss=True),
            st('nokey', f'actions/cache@{v}', path='data', key="${{ inputs.key }}"),
            st('nopath', f'actions/cache@{v}', path='', key='k'),
            st('blank', r, path='data', key='  '),
            oc('miss', 'nokey', 'nopath', 'blank'), sh('echo "DIFF::hit=[${{ steps.miss.outputs.cache-hit }}]"')]
fx('cache3', 'Errors of actions/cache v3 (process.exit(0) after setFailed).', {'v3': cj('v3'), 'v331': cj('v3.3.1'), 'v400': cj('v4.0.0'), 'v402': cj('v4.0.2'), 'v4': cj('v4')})

def mj(v):
    t = v.replace('.', '')
    return {'u' + t: [mk, {'uses': 'actions/upload-artifact@v4', 'with': {'name': t + '-part', 'path': 'data', 'include-hidden-files': True}}],
            'm' + t: ([sh('sleep 5'), st('merge', f'actions/upload-artifact/merge@{v}', name=t + 'all', pattern=t + '-*'), sh('sleep 5'),
                       {'uses': 'actions/download-artifact@v4', 'with': {'name': t + 'all', 'path': 'out'}, 'continue-on-error': True}, oc('merge'),
                       sh('echo "DIFF::files=$(cd out && find . -type f | sort | tr "\\n" " ")"')], {'needs': 'u' + t})}
fx('merge', 'upload-artifact/merge before v4.4.0 keeps hidden files.', {**mj('v4.3.6'), **mj('v4.0.0'), **mj('v4.4.0'), **mj('v4')})

fx('spell', 'Inputs whose letter case matters: architecture X64 (runner.arch), Stable, LTS/Jod, Latest.', {
    'node': [st('arch', 'actions/setup-node@v6', node_version='22', architecture='${{ runner.arch }}'), st('archlow', 'actions/setup-node@v6', node_version='22', architecture='x64'),
             st('lts', 'actions/setup-node@v6', node_version='LTS/Jod'), st('ltslow', 'actions/setup-node@v6', node_version='lts/jod'), st('ltsstar', 'actions/setup-node@v6', node_version='LTS/*'), st('latest', 'actions/setup-node@v6', node_version='Latest'),
             oc('arch', 'archlow', 'lts', 'ltslow', 'ltsstar', 'latest')],
    'python': [st('arch', 'actions/setup-python@v6', python_version='3.13', architecture='${{ runner.arch }}'), st('archlow', 'actions/setup-python@v6', python_version='3.13', architecture='x64'), oc('arch', 'archlow')],
    'go': [st('arch', 'actions/setup-go@v6', go_version='1.25', architecture='${{ runner.arch }}', cache=False), st('archlow', 'actions/setup-go@v6', go_version='1.25', architecture='x64', cache=False),
           st('stable', 'actions/setup-go@v6', go_version='Stable', cache=False), st('stablelow', 'actions/setup-go@v6', go_version='stable', cache=False), oc('arch', 'archlow', 'stable', 'stablelow')],
    'java': [st('arch', 'actions/setup-java@v5', java_version='21', distribution='temurin', architecture='${{ runner.arch }}'), st('archlow', 'actions/setup-java@v5', java_version='21', distribution='temurin', architecture='x64'), oc('arch', 'archlow')],
    'bunuv': [st('bun1', 'oven-sh/setup-bun@v1', bun_version='Latest'), st('bun2', 'oven-sh/setup-bun@v2', bun_version='Latest'), st('uv7', 'astral-sh/setup-uv@v7', version='Latest', enable_cache=False),
              st('uv5', 'astral-sh/setup-uv@v5', version='Latest', enable_cache=False), st('uvlow', 'astral-sh/setup-uv@v7', version='latest', enable_cache=False), oc('bun1', 'bun2', 'uv7', 'uv5', 'uvlow')]})

def uj(v):
    u = f'astral-sh/setup-uv@{v}'
    return [st('space', u, version='>=0.9 <0.12', enable_cache=False), st('comma', u, version='>=0.9,<0.12', enable_cache=False),
            st('strategy', u, version='0.11.x', resolution_strategy='Highest', enable_cache=False), st('noproject', u, version='0.11.x', no_project='${{ inputs.np }}', enable_cache=False),
            st('python', u, version='0.11.x', python_version='3.13', enable_cache=False), oc('space', 'comma', 'strategy', 'noproject', 'python'), sh('echo "DIFF::pydir=${UV_PYTHON_INSTALL_DIR:+set}"')]
fx('uv', 'setup-uv version with a space-separated range, resolution-strategy Highest, no-project empty.', {'v6': uj('v6'), 'v7': uj('v7'), 'v10': uj('v10.4.2')})

fx('gocache3', 'setup-go v3 cache: true with no dependency file.', {'v' + str(i): [st('go', f'actions/setup-go@{v}', go_version='1.25', cache=True), oc('go')] for i, v in ((3, 'v3'), (4, 'v4'), (6, 'v6'))})

def pj(v):
    return [{'run': 'echo "DIFF::before=$(python3 -c \'import sys; print(sys.version_info[1])\')"'},
            st('pip', f'actions/setup-python@{v}', python_version='3.13', pip_install='-r missing.txt'), oc('pip'),
            sh('echo "DIFF::out=${{ steps.pip.outputs.python-version }}" | sed "s/\\(3\\.[0-9]*\\)\\..*/\\1/"', 'echo "DIFF::loc=${pythonLocation:+set}"', 'echo "DIFF::after=$(python -c \'import sys; print(sys.version_info[:2])\')"')]
fx('pipfail', 'setup-python pip-install that fails: outputs, env and PATH.', {'v6': pj('v6'), 'v7': pj('v7')})

def kj(v):
    c = 'git config --show-origin --get-regexp "extraheader|includeif" 2>/dev/null | grep -c .'
    r = []
    for n, x in (('empty', "${{ inputs.keep }}"), ('off', False), ('on', True)):
        r += [st(n, f'actions/checkout@{v}', persist_credentials=x), sh(f'echo "DIFF::cred.{n}=$([ "$({c})" -gt 0 ] && echo yes || echo no)"'), sh('git config --local --get-regexp "." | cut -d" " -f1 | sort -u | tr "\\n" " "')]
    return r
fx('cred', 'checkout persist-credentials with an empty value.', {'v4': kj('v4'), 'v5': kj('v5'), 'v7': kj('v7')})

def sj(v):
    return [{'uses': f'actions/checkout@{v}', 'with': {'sparse-checkout': 'sub'}}, sh('echo "DIFF::first=$(ls -d */ | tr "\\n" " ")"'),
            {'uses': f'actions/checkout@{v}'}, sh('echo "DIFF::second=$(ls -d */ | tr "\\n" " ")"')]
fx('sparse', 'A second checkout without sparse-checkout after a sparse one, by tag.', {'v3': sj('v3'), 'v410': sj('v4.1.0'), 'v412': sj('v4.1.2'), 'v4': sj('v4'), 'v7': sj('v7')},
   {'sub/a.txt': 'a\n', 'other/b.txt': 'b\n', 'more/c.txt': 'c\n'})

fx('nodeabs', 'setup-node node-version-file with an absolute path.', {'n' + v.replace('.', ''): [CO, st('abs', f'actions/setup-node@{v}', node_version_file='${{ github.workspace }}/.nvmrc'), st('rel', f'actions/setup-node@{v}', node_version_file='.nvmrc'), oc('abs', 'rel')]
   for v in ('v6', 'v7.0.0', 'v7.1.0', 'v7')}, {'.nvmrc': '22\n'})

fx('up', 'upload-artifact: a bad name with no files, overwrite with a failing create, duplicate ids.', {'u' + str(v): [
    mk, st('badname', f'actions/upload-artifact@v{v}', name='a/b', path='nofile'), st('badfile', f'actions/upload-artifact@v{v}', name='a/b', path='data'),
    {'id': 'one', 'uses': f'actions/upload-artifact@v{v}', 'with': {'name': f'ow{v}', 'path': 'data'}}, sh('sleep 5'),
    st('over', f'actions/upload-artifact@v{v}', name=f'ow{v}', path='data', overwrite=True, retention_days='-1'), sh('sleep 5'),
    st('get', 'actions/download-artifact@v5', name=f'ow{v}', path='o'), oc('badname', 'badfile', 'over', 'get')] for v in (4, 7)})

fx('typo', 'Misspelled inputs of shimmed actions.', {'t': [
    st('co', 'actions/checkout@v5', **{'fetch_depth': 0, 'ref_name': 'x'}) | {'with': {'fetch_depth': 0}},
    st('node', 'actions/setup-node@v6') | {'with': {'node_version': '22'}}, st('py', 'actions/setup-python@v6') | {'with': {'python-verison': '3.13'}},
    st('go', 'actions/setup-go@v6') | {'with': {'go-version': '1.25', 'cache': False, 'go-verison-file': 'go.mod'}},
    mk, st('cache', 'actions/cache@v4') | {'with': {'path': 'data', 'key': 'mo-typo-${{ github.run_id }}', 'restore-key': 'mo-'}},
    st('up', 'actions/upload-artifact@v4') | {'with': {'name': 'typo', 'path': 'data', 'retention': 1}},
    st('uv', 'astral-sh/setup-uv@v7') | {'with': {'python': '3.13', 'enable-cache': False}},
    oc('co', 'node', 'py', 'go', 'cache', 'up', 'uv')],
  'local': [CO, {'uses': './act', 'with': {'nope': 'x'}}, {'uses': 'actions/github-script@v8', 'with': {'script': 'core.info("x")', 'nope': 'x'}}]},
  {'act/action.yml': 'name: a\ndescription: a\ninputs: {a: {description: a}}\nruns: {using: composite, steps: [{run: "echo hi", shell: bash}]}\n'})

fx('oldtags', 'setup-bun v2.0.x with a range, setup-python v4.0-v4.7 with pyproject.toml or .tool-versions, checkout v3 with filter.', {
  'bun': [st('v200', 'oven-sh/setup-bun@v2.0.0', bun_version='1.3.x'), st('v201', 'oven-sh/setup-bun@v2.0.1', bun_version='1.3.x'), st('v202', 'oven-sh/setup-bun@v2.0.2', bun_version='1.3.x'), st('v2', 'oven-sh/setup-bun@v2', bun_version='1.3.x'), oc('v200', 'v201', 'v202', 'v2')],
  'py': [CO] + [st(f'p{i}{f[0]}', f'actions/setup-python@{v}', python_version_file={'t': '.tool-versions', 'p': 'pyproject.toml', 'm': 'multi'}[f]) for i, v in enumerate(('v4.0.0', 'v4.5.0', 'v4')) for f in 'tpm']
        + [oc(*[f'p{i}{f}' for i in range(3) for f in 'tpm'])],
  'filter': [{'uses': 'actions/checkout@v3', 'with': {'filter': 'blob:none'}}, sh('echo "DIFF::v3=$(git config remote.origin.partialclonefilter || echo none)"'), sh('find . -mindepth 1 -delete'),
             {'uses': 'actions/checkout@v4', 'with': {'filter': 'blob:none'}}, sh('echo "DIFF::v4=$(git config remote.origin.partialclonefilter || echo none)"')]},
  {'.tool-versions': 'python 3.13\n', 'pyproject.toml': '[project]\nname="a"\nversion="1"\nrequires-python=">=3.13"\n', 'multi': '3.13\n3.12\n'})

_pv = ('v4.6.1', 'v4.7.0', 'v4', 'v5.4.0', 'v5.5.0', 'v5', 'v6')
fx('pyfile', 'setup-python python-version-file formats by tag; setup-bun v2.0.x with a range.', {
  'p' + v.replace('.', ''): [CO, st('tool', f'actions/setup-python@{v}', python_version_file='.tool-versions'), st('proj', f'actions/setup-python@{v}', python_version_file='pyproject.toml'),
        st('multi', f'actions/setup-python@{v}', python_version_file='.python-version'), oc('tool', 'proj', 'multi')] for v in _pv} | {
  'bun': [st(v.replace('.', ''), f'oven-sh/setup-bun@{v}', bun_version='1.3.x') for v in ('v2.0.1', 'v2.0.2', 'v2.1.0', 'v2')] + [oc('v201', 'v202', 'v210', 'v2')]},
  {'.tool-versions': 'python 3.13\n', 'pyproject.toml': '[project]\nname="a"\nversion="1"\nrequires-python=">=3.13"\n', '.python-version': '3.13\n3.12\n'})
