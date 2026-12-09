#!/usr/bin/env python3
"""TA: action library for remote-action ref resolution tests.

  ta_pub.py publish   build commits A (fx/ta-lib) and B (fx/ta-lib2, child of A) in %TEMP%/ta/lib
                      with fixed dates, push them and the odd refs below (all at A) to sankalphs/lci-difftest
  ta_pub.py publish wf  push only fx/ta-wf (commit C, a workflow_call-only reusable workflow)
  ta_pub.py delete    delete every fxtag-ta-* tag and the odd fx/ta-* branches; keeps fx/ta-lib, fx/ta-lib2, fx/ta-wf
                      and the finding 3 branches (KEEP); `delete --all` also deletes the KEEP branches
  ta_pub.py shas      print the SHAs (also written to findings/ta_refs.json)
No .github/workflows in the library, so pushes start no runs.
"""
import json, os, shutil, subprocess, sys, tempfile

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/sankalphs/lci-difftest.git'
TMP = os.path.join(tempfile.gettempdir(), 'ta')
LIB = os.path.join(TMP, 'lib')
REFS = os.path.join(ROOT, 'findings', 'ta_refs.json')
ENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
           GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
           GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')

# Odd branch names (all at commit A). Keys are case ids used by ta_gen.py.
ODD_BRANCHES = {
    'o_uni': 'fx/ta-ü/ß',
    'o_plus': 'fx/ta-a+b',
    'o_hash': 'fx/ta-a#b',
    'o_pct': 'fx/ta-a%41',
    'o_amp': 'fx/ta-a&b',
    'o_apos': "fx/ta-a'b",
    'o_punct': 'fx/ta-a,b;c=d',
    'o_dollar': 'fx/ta-a$b',
    'o_paren': 'fx/ta-(x){y}',
    'o_bang': 'fx/ta-a!b',
    'o_lt': 'fx/ta-a<b>',
    'o_pipe': 'fx/ta-a|b',
    'o_quote': 'fx/ta-a"b',
    'o_btick': 'fx/ta-a`b',
    'o_emoji': 'fx/ta-\U0001f642',
}
KEEP = ('o_lt', 'o_pipe', 'o_quote')  # finding 3 repro branches; `delete --all` deletes them too
TAGS_LW = {'fxtag-ta-lw': 'A', 'fxtag-ta-ü': 'A'}
TAGS_ANN = {'fxtag-ta-ann': 'A', 'fxtag-ta-tree': 'TREE'}

NODE_ACTION = """name: ta-node
description: prints what a node action sees
inputs:
  tag:
    description: marker prefix
    required: true
runs:
  using: node24
  main: index.js
"""
NODE_JS = r"""const fs = require('fs'), p = require('path');
const t = process.env.INPUT_TAG || 'x';
const ap = process.env.GITHUB_ACTION_PATH || '';
let ver = 'none';
try { ver = fs.readFileSync(p.join(__dirname, '..', 'VERSION'), 'utf8').trim(); } catch (e) {}
console.log(`DIFF::${t}.ver=${ver}`);
console.log(`DIFF::${t}.aref=${process.env.GITHUB_ACTION_REF}`);
console.log(`DIFF::${t}.arepo=${process.env.GITHUB_ACTION_REPOSITORY}`);
console.log(`DIFF::${t}.apath_tail=${p.basename(ap)}`);
console.log(`DIFF::${t}.dirname_tail=${p.basename(__dirname)}`);
"""
CALLED = """name: ta-called
on:
  workflow_call:
    inputs:
      tag:
        type: string
        required: true
jobs:
  called:
    runs-on: ${{ inputs.tag == 'w' && 'windows-latest' || 'ubuntu-latest' }}
    steps:
      - shell: bash
        run: echo "DIFF::called_${{ inputs.tag }}.ran=yes"
"""


def comp(which):
    return f"""name: ta-comp-{which}
description: composite that names itself
inputs:
  tag:
    description: marker prefix
    required: true
runs:
  using: composite
  steps:
    - shell: bash
      run: |
        echo "DIFF::${{{{ inputs.tag }}}}.which={which}"
        echo "DIFF::${{{{ inputs.tag }}}}.ver=$(cat "$GITHUB_ACTION_PATH/../VERSION" 2>/dev/null || echo none)"
"""


def git(*args, cwd=LIB, inp=None):
    r = subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'core.symlinks=false', *args], cwd=cwd, env=ENV,
                       input=inp, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        sys.exit(f'git {args}: {r.stderr}')
    return r.stdout.strip()


def write(rel, text):
    path = os.path.join(LIB, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def build():
    if os.path.exists(LIB):
        shutil.rmtree(LIB, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    os.makedirs(LIB)
    git('init', '-q', '-b', 'ta-build')
    write('VERSION', 'a\n')
    write('README.md', 'TA action library (difftest). No workflows here.\n')
    write('.gitattributes', '* -text\n')
    write('n/action.yml', NODE_ACTION)
    write('n/index.js', NODE_JS)
    write('c/action.yml', comp('c'))
    write('dirtest/action.yml/keep.txt', 'a directory named action.yml\n')
    write('dirtest/action.yaml', comp('dirtest-yaml'))
    for d, which in [('sp ace', 'space'), ('ünï', 'uni'), ('pct%41', 'pct'), ('hash#x', 'hash')]:
        write(f'{d}/action.yml', comp(which))
    git('add', '-A')
    # symyml/action.yml is a symlink to ../c/action.yml (mode 120000), made without core.symlinks.
    blob = git('hash-object', '-w', '--stdin', inp='../c/action.yml')
    git('update-index', '--add', '--cacheinfo', f'120000,{blob},symyml/action.yml')
    e = dict(GIT_AUTHOR_DATE='2026-12-09T10:00:00Z', GIT_COMMITTER_DATE='2026-12-09T10:00:00Z')
    ENV.update(e)
    git('commit', '-q', '-m', 'ta library A')
    a = git('rev-parse', 'HEAD')
    tree = git('rev-parse', 'HEAD^{tree}')
    write('VERSION', 'b\n')
    git('add', '-A')
    ENV.update(GIT_AUTHOR_DATE='2026-12-09T10:01:00Z', GIT_COMMITTER_DATE='2026-12-09T10:01:00Z')
    git('commit', '-q', '-m', 'ta library B')
    b = git('rev-parse', 'HEAD')
    # C (fx/ta-wf, child of A): a reusable workflow (on: workflow_call only, so a push starts no run).
    git('checkout', '-q', '-b', 'ta-wf', a)
    write('.github/workflows/ta-called.yml', CALLED)
    git('add', '-A')
    ENV.update(GIT_AUTHOR_DATE='2026-12-09T10:03:00Z', GIT_COMMITTER_DATE='2026-12-09T10:03:00Z')
    git('commit', '-q', '-m', 'ta library C (reusable workflow)')
    c = git('rev-parse', 'HEAD')
    git('checkout', '-q', 'ta-build')
    ENV.update(GIT_COMMITTER_DATE='2026-12-09T10:02:00Z')
    git('tag', '-a', '-m', 'annotated', 'fxtag-ta-ann', a)
    git('tag', '-a', '-m', 'annotated tag of a tree', 'fxtag-ta-tree', tree)
    shas = {'A': a, 'B': b, 'C': c, 'TREE': tree, 'ann_obj': git('rev-parse', 'fxtag-ta-ann'),
            'tree_tag_obj': git('rev-parse', 'fxtag-ta-tree')}
    json.dump({'shas': shas, 'odd': ODD_BRANCHES}, open(REFS, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return shas


def publish():
    s = build()
    if len(sys.argv) > 2 and sys.argv[2] == 'wf':  # only the reusable-workflow branch
        specs = [f'+{s["C"]}:refs/heads/fx/ta-wf']
        for sp in specs:
            subprocess.run(['git', 'push', '-q', URL, sp], cwd=LIB, env=ENV, check=True)
        print(json.dumps(s))
        return
    specs = [f'+{s["A"]}:refs/heads/fx/ta-lib', f'+{s["B"]}:refs/heads/fx/ta-lib2', f'+{s["C"]}:refs/heads/fx/ta-wf',
             '+refs/tags/fxtag-ta-ann:refs/tags/fxtag-ta-ann', '+refs/tags/fxtag-ta-tree:refs/tags/fxtag-ta-tree']
    specs += [f'+{s[v]}:refs/tags/{k}' for k, v in TAGS_LW.items()]
    specs += [f'+{s["A"]}:refs/heads/{b}' for b in ODD_BRANCHES.values()]
    for sp in specs:  # one by one: a refused name must not stop the others
        r = subprocess.run(['git', 'push', '-q', URL, sp], cwd=LIB, env=ENV, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        print('OK ' if r.returncode == 0 else 'ERR', sp.split(':', 1)[1], r.stderr.strip()[-300:] if r.returncode else '')
    print(json.dumps(s))


def delete():
    keep = set() if '--all' in sys.argv else {ODD_BRANCHES[k] for k in KEEP}
    refs = [f'refs/tags/{t}' for t in list(TAGS_LW) + list(TAGS_ANN)] + \
           [f'refs/heads/{b}' for b in ODD_BRANCHES.values() if b not in keep]
    os.makedirs(TMP, exist_ok=True)
    for r in refs:
        p = subprocess.run(['git', 'push', '-q', URL, '--delete', r], cwd=TMP, env=ENV, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
        print('deleted' if p.returncode == 0 else 'ERR', r, p.stderr.strip()[-200:] if p.returncode else '')


if __name__ == '__main__':
    {'publish': publish, 'delete': delete, 'shas': lambda: print(json.dumps(build()))}[sys.argv[1]]()
