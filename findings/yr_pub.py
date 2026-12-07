#!/usr/bin/env python3
"""YR: publish the remote-action library to sankalphs/lci-difftest.

Usage (from D:\\Coding\\lci-difftest): python findings/yr_pub.py publish | delete
publish: builds fixtures/yr-lib (commit A) and child commits, pushes
  fx/yr-lib (A), tags yr-lt (light, A), yr-at (annotated, A), yr-at2 (tag of yr-at), yr-pkg@1.0 (light, A),
  tag yr-dup (B, VERSION dup-tag), branch yr-dup (C, VERSION dup-branch), fx/yr-del (D, deleted at once),
  fx/yr-lib2 (E: export-ignore/export-subst), fx/yr-lib3 (F: real LFS object).
  Writes findings/yr_refs.json with the SHAs.
delete [--all]: deletes the yr-* tags (not yr-pkg@1.0 unless --all) and the yr-dup branch (not fx/yr-lib*).
"""
import json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/sankalphs/lci-difftest'
ENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
           GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
           GIT_AUTHOR_DATE='2026-12-07T00:00:00Z', GIT_COMMITTER_DATE='2026-12-07T00:00:00Z')
TAGS = ['yr-lt', 'yr-at', 'yr-at2', 'yr-pkg@1.0', 'yr-dup']


def git(tmp, *a, inp=None):
    r = subprocess.run(['git', '-c', 'core.autocrlf=false', '-C', tmp] + list(a), input=inp, env=ENV,
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit('git %s failed: %s %s' % (a, r.stdout, r.stderr))
    return r.stdout.strip()


def push(tmp, *refspecs, lfs=False):
    for attempt in range(3):
        r = subprocess.run(['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q', '--force']
                           + ([] if lfs else ['--no-verify']) + [URL] + list(refspecs), env=ENV)
        if r.returncode == 0:
            return
        time.sleep(10)
    raise SystemExit('push failed: %s' % (refspecs,))


def put(base, files):
    for rel, data in files.items():
        p = os.path.join(base, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f:
            f.write(data.encode() if isinstance(data, str) else data)


INFO = r'''name: yr info
inputs:
  tag:
    default: info
outputs:
  version:
    value: ${{ steps.s.outputs.version }}
runs:
  using: composite
  steps:
    - id: s
      shell: bash
      run: |
        t='${{ inputs.tag }}'
        v=$(cat "$GITHUB_ACTION_PATH/../VERSION")
        echo "DIFF::$t.version=$v"
        echo "version=$v" >> "$GITHUB_OUTPUT"
        echo "DIFF::$t.ctx_repo=${{ github.action_repository }}"
        echo "DIFF::$t.ctx_ref=${{ github.action_ref }}"
        echo "DIFF::$t.env_repo=$GITHUB_ACTION_REPOSITORY"
        echo "DIFF::$t.env_ref=$GITHUB_ACTION_REF"
        p='${{ github.action_path }}'
        echo "DIFF::$t.path_tail=${p##*[\\/]}"
        echo "DIFF::$t.path_same=$([ "$p" = "$GITHUB_ACTION_PATH" ] && echo yes || echo no)"
        echo "DIFF::$t.files=$(cd "$GITHUB_ACTION_PATH" && ls -A | tr '\n' ',')"
'''


def comp(lines):
    body = ''.join('        %s\n' % l for l in lines)
    return 'runs:\n  using: composite\n  steps:\n    - shell: bash\n      run: |\n' + body


LIB_A = {
    '.gitattributes': '* -text\n',
    'VERSION': 'lib\n',
    'README.md': 'yr remote-action library (difftest)\n',
    'action.yml': comp(['echo "DIFF::root.version=$(cat "$GITHUB_ACTION_PATH/VERSION")"']),
    'info/action.yml': INFO,
    'lower/action.yml': comp(['echo "DIFF::lower=ran"']),
    'both/action.yml': comp(['echo "DIFF::both.file=yml"']),
    'both/action.yaml': comp(['echo "DIFF::both.file=yaml"']),
    'dockpre/action.yml': comp(['echo "DIFF::dockpre.file=yml"']),
    'dockpre/Dockerfile': 'FROM alpine:3.20\nENTRYPOINT ["sh", "-c", "echo DIFF::dockpre.file=docker"]\n',
    'bom/action.yml': ('\ufeffname: bom\r\nruns:\r\n  using: composite\r\n  steps:\r\n    - shell: bash\r\n'
                       '      run: |\r\n        v="abc"\r\n        echo "DIFF::bom.len=${#v}"\r\n'),
    'nodesub/action.yml': ('name: nodesub\ninputs:\n  who:\n    default: nobody\noutputs:\n  padded:\n'
                           '    description: p\nruns:\n  using: node24\n  main: dist/index.js\n  post: dist/post.js\n'),
    'nodesub/dist/index.js': (
        "const fs = require('fs'), path = require('path');\n"
        "const pad = require('yr-pad');\n"
        "const o = s => console.log(s);\n"
        "o('DIFF::nodesub.pad=' + pad('x', 4));\n"
        "o('DIFF::nodesub.dirtail=' + path.basename(__dirname));\n"
        "o('DIFF::nodesub.env_repo=' + (process.env.GITHUB_ACTION_REPOSITORY || ''));\n"
        "o('DIFF::nodesub.env_ref=' + (process.env.GITHUB_ACTION_REF || ''));\n"
        "o('DIFF::nodesub.input=' + (process.env.INPUT_WHO || ''));\n"
        "o('DIFF::nodesub.cwd_ws=' + (path.resolve(process.cwd()) === path.resolve(process.env.GITHUB_WORKSPACE)));\n"
        "o('DIFF::nodesub.version=' + fs.readFileSync(path.join(__dirname, '..', '..', 'VERSION'), 'utf8').trim());\n"
        "fs.appendFileSync(process.env.GITHUB_OUTPUT, 'padded=' + pad('y', 3) + '\\n');\n"
        "fs.appendFileSync(process.env.GITHUB_STATE, 'from_main=1\\n');\n"),
    'nodesub/dist/post.js': "console.log('DIFF::nodesub.post=ran-' + (process.env.STATE_from_main || 'none'));\n",
    'nodesub/node_modules/yr-pad/package.json': '{"name": "yr-pad", "version": "1.0.0", "main": "index.js"}\n',
    'nodesub/node_modules/yr-pad/index.js': "module.exports = (s, n) => s.padStart(n, '-');\n",
    'nodeup/action.yml': 'name: nodeup\nruns:\n  using: node24\n  main: ../shared/main.js\n',
    'shared/main.js': ("const path = require('path');\n"
                       "console.log('DIFF::nodeup=ran');\n"
                       "console.log('DIFF::nodeup.dirtail=' + path.basename(__dirname));\n"),
    'nested/action.yml': r'''name: nested
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::nested.before=${{ github.action_repository }}|$GITHUB_ACTION_REPOSITORY|${{ github.action_ref }}|$GITHUB_ACTION_REF"
    - id: in
      uses: sankalphs/lci-difftest/info@yr-lt
      with:
        tag: nested_inner
    - uses: ./yr-local
    - shell: bash
      run: echo "DIFF::nested.after=${{ steps.in.outputs.version }}|${{ github.action_repository }}|$GITHUB_ACTION_REPOSITORY|${{ github.action_ref }}"
''',
    'nestbad/action.yml': r'''name: nestbad
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::nestbad.first=ran"
    - uses: sankalphs/lci-difftest/info@yr-no-such-ref
    - shell: bash
      run: echo "DIFF::nestbad.last=ran"
''',
    'symf/action.yml': comp(['echo "DIFF::symf.link=$(cat "$GITHUB_ACTION_PATH/link.txt")"',
                             'echo "DIFF::symf.islink=$([ -L "$GITHUB_ACTION_PATH/link.txt" ] && echo yes || echo no)"']),
}
SYMLINKS_A = {'symdir': 'info', 'symf/link.txt': '../VERSION'}

LIB2 = {
    '.gitattributes': ('* -text\nexp/ign.txt export-ignore\nexp/igndir export-ignore\n'
                       'exp/subst.txt export-subst\n'),
    'VERSION': 'lib2\n',
    'exp/action.yml': comp(['echo "DIFF::exp.files=$(cd "$GITHUB_ACTION_PATH" && ls -A | tr \'\\n\' \',\')"',
                            'echo "DIFF::exp.subst=$(cat "$GITHUB_ACTION_PATH/subst.txt")"']),
    'exp/ign.txt': 'ignored\n',
    'exp/igndir/x.txt': 'ignored dir\n',
    'exp/subst.txt': 'author=$Format:%an$\n',
}

LIB3 = {
    '.gitattributes': '* -text\nlfs/real.bin filter=lfs diff=lfs merge=lfs -text\n',
    'VERSION': 'lib3\n',
    'lfs/action.yml': comp(['echo "DIFF::lfs.head=$(head -c 7 "$GITHUB_ACTION_PATH/real.bin")"',
                            'echo "DIFF::lfs.size=$(wc -c < "$GITHUB_ACTION_PATH/real.bin" | tr -d \' \')"']),
    'lfs/real.bin': 'yr real lfs content\n',
}


def commit(tmp, msg):
    git(tmp, 'add', '-A')
    git(tmp, 'commit', '-qm', msg)
    return git(tmp, 'rev-parse', 'HEAD')


def publish():
    tmp = tempfile.mkdtemp(prefix='yrlib-')
    git(tmp, 'init', '-q', '-b', 'fx/yr-lib')
    git(tmp, 'config', 'core.symlinks', 'false')
    # The publish repo must not smudge/clean lfs except for LIB3 (set there).
    put(tmp, LIB_A)
    git(tmp, 'add', '-A')
    for link, target in SYMLINKS_A.items():
        blob = git(tmp, 'hash-object', '-w', '--stdin', inp=target)
        git(tmp, 'update-index', '--add', '--cacheinfo', '120000,' + blob + ',' + link)
    git(tmp, 'commit', '-qm', 'yr-lib A')
    refs = {'A': git(tmp, 'rev-parse', 'HEAD')}
    git(tmp, 'tag', 'yr-lt')
    git(tmp, 'tag', 'yr-pkg@1.0')
    git(tmp, 'tag', '-a', 'yr-at', '-m', 'annotated yr-at')
    git(tmp, 'tag', '-a', 'yr-at2', 'yr-at', '-m', 'tag of tag')
    ls = git(tmp, 'ls-tree', '-r', '--name-only', 'HEAD')
    assert 'nodesub/node_modules/yr-pad/index.js' in ls, ls
    # B, C, D: children of A with another VERSION
    for key, ver in (('B', 'dup-tag'), ('C', 'dup-branch'), ('D', 'deleted')):
        git(tmp, 'checkout', '-q', '--detach', refs['A'])
        put(tmp, {'VERSION': ver + '\n'})
        refs[key] = commit(tmp, 'yr-lib ' + key)
    git(tmp, 'tag', 'yr-dup', refs['B'])
    # E: export attributes
    git(tmp, 'checkout', '-q', '--detach', refs['A'])
    put(tmp, LIB2)
    refs['E'] = commit(tmp, 'yr-lib2 E')
    # F: real lfs object
    git(tmp, 'checkout', '-q', '--detach', refs['A'])
    put(tmp, LIB3)
    subprocess.run(['git', '-C', tmp, 'lfs', 'install', '--local'], check=True, env=ENV)
    refs['F'] = commit(tmp, 'yr-lib3 F')
    print(git(tmp, 'lfs', 'ls-files'))
    push(tmp, refs['A'] + ':refs/heads/fx/yr-lib', refs['C'] + ':refs/heads/yr-dup',
         refs['D'] + ':refs/heads/fx/yr-del', refs['E'] + ':refs/heads/fx/yr-lib2')
    push(tmp, refs['F'] + ':refs/heads/fx/yr-lib3', lfs=True)
    push(tmp, *['refs/tags/%s:refs/tags/%s' % (t, t) for t in TAGS])
    push(tmp, ':refs/heads/fx/yr-del')
    refs['at_obj'] = git(tmp, 'rev-parse', 'yr-at')
    json.dump(refs, open(os.path.join(ROOT, 'findings', 'yr_refs.json'), 'w'), indent=1)
    print(json.dumps(refs, indent=1))
    shutil.rmtree(tmp, ignore_errors=True)


LIB4 = {
    'VERSION': 'lib4\n',
    'nestiff/action.yml': r'''name: nestiff
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::nestiff.first=ran"
    - if: false
      uses: sankalphs/lci-difftest/info@yr-no-such-ref
    - shell: bash
      run: echo "DIFF::nestiff.last=ran"
''',
    'nestgit/action.yml': r'''name: nestgit
runs:
  using: composite
  steps:
    - uses: sankalphs/lci-difftest.git/info@fx/yr-lib
      with:
        tag: nestgit_inner
''',
}


def lib4():
    """G: child of A with nested-action cases, branch fx/yr-lib4."""
    refs = json.load(open(os.path.join(ROOT, 'findings', 'yr_refs.json')))
    tmp = tempfile.mkdtemp(prefix='yrlib4-')
    git(tmp, 'init', '-q')
    git(tmp, 'fetch', '-q', '--depth', '1', URL, 'refs/heads/fx/yr-lib')
    git(tmp, 'checkout', '-q', '--detach', refs['A'])
    put(tmp, LIB4)
    refs['G'] = commit(tmp, 'yr-lib4 G')
    push(tmp, refs['G'] + ':refs/heads/fx/yr-lib4')
    json.dump(refs, open(os.path.join(ROOT, 'findings', 'yr_refs.json'), 'w'), indent=1)
    print('G', refs['G'])
    shutil.rmtree(tmp, ignore_errors=True)


def delete():
    tmp = tempfile.mkdtemp(prefix='yrdel-')
    git(tmp, 'init', '-q')
    # yr-pkg@1.0 is KEPT: finding 2 needs it (pass --all to delete it too).
    tags = TAGS if '--all' in sys.argv else [t for t in TAGS if t != 'yr-pkg@1.0']
    push(tmp, *[':refs/tags/' + t for t in tags] + [':refs/heads/yr-dup'])
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    {'publish': publish, 'delete': delete, 'lib4': lib4}[sys.argv[1]]()
