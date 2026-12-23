#!/usr/bin/env python3
"""Library branches of round PC (fixed dates, so a rerun gives the same SHAs). Writes findings/pc_refs.json.

fx/pc-lib1: commits A, B (head): say/ calc/ pylint/ nest/ nest2/ selfd/ selfl/ and a root action.
fx/pc-lib2: commits C, D (head): say/, called workflows with their own actions.lock.
fx/pc-lib3: one commit E: actions that do not load, and actions with a failing pre/post.
"""
import json, os, subprocess, sys, tempfile, textwrap
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'https://github.com/sankalphs/lci-difftest.git'
R = 'sankalphs/lci-difftest'


def d(s):
    return textwrap.dedent(s).lstrip('\n')


def say(ver, tag='say'):
    return d(f'''
        name: {tag}
        inputs:
          k: {{default: say}}
        runs:
          using: composite
          steps:
            - shell: bash
              run: echo "DIFF::${{{{ inputs.k }}}}={ver}"
        ''')


def comp(name, *uses):
    s = f'name: {name}\ninputs:\n  k: {{default: {name}}}\nruns:\n  using: composite\n  steps:\n'
    s += '    - {shell: bash, run: \'echo "DIFF::${{ inputs.k }}.start=1"\'}\n'
    for i, u in enumerate(uses):
        s += f'    - uses: {u}\n      with: {{k: "${{{{ inputs.k }}}}.n{i}"}}\n'
    return s


def calc(good):
    # planted bug in B: the median of an even list takes one middle value
    med = '(s[m - 1] + s[m]) / 2' if good else 's[m]'
    return {
        'calc/action.yml': "name: calc\ninputs:\n  nums: {required: true}\n  want: {default: ''}\noutputs:\n  median: {description: m}\n"
                           "runs:\n  using: node24\n  main: index.js\n  post: post.js\n",
        'calc/index.js': d(f'''
            const fs = require('fs');
            const s = process.env.INPUT_NUMS.split(',').map(Number).sort((a, b) => a - b);
            const m = Math.floor(s.length / 2);
            const med = s.length % 2 ? s[m] : {med};
            fs.appendFileSync(process.env.GITHUB_OUTPUT, `median=${{med}}\\n`);
            console.log(`DIFF::calc.median=${{med}}`);
            const want = process.env.INPUT_WANT;
            if (want && Number(want) !== med) {{ console.log(`::error::median ${{med}}, want ${{want}}`); process.exitCode = 1; }}
            '''),
        'calc/post.js': "console.log('calc post');\n",
    }


LINT = '''
    import ast, pathlib, sys
    MAX = {maxlen}
    bad = 0
    for p in sorted(pathlib.Path(sys.argv[1]).rglob('*.py')):
        src = p.read_text()
        for n, line in enumerate(src.splitlines(), 1):
            if len(line) > MAX:
                bad += 1
                print(f'{{p}}:{{n}}: line too long')
        tree = ast.parse(src)
        names = {{x.id for x in ast.walk(tree) if isinstance(x, ast.Name)}} | {{x.value.id for x in ast.walk(tree) if isinstance(x, ast.Attribute) and isinstance(x.value, ast.Name)}}
        for node in tree.body:
            if isinstance(node, ast.Import):
                for a in node.names:
                    if {unused} and a.name not in names:
                        bad += 1
                        print(f'{{p}}:{{node.lineno}}: unused import {{a.name}}')
    print(f'DIFF::pylint.bad={{bad}}')
    sys.exit(1 if bad else 0)
    '''


def lint(unused):
    return {'pylint/action.yml': d('''
        name: pylint
        inputs:
          path: {default: src}
        runs:
          using: composite
          steps:
            - shell: bash
              run: python3 "$GITHUB_ACTION_PATH/lint.py" "${{ inputs.path }}"
        '''), 'pylint/lint.py': d(LINT.format(maxlen=100, unused=unused))}


def lib1(v, good):
    f = {'action.yml': say(v, 'root'), 'say/action.yml': say(v), 'VERSION': v + '\n',
         'nest/action.yml': comp('nest', f'{R}/say@fx/pc-lib1'),
         'nest2/action.yml': comp('nest2', f'{R}/say@fx/pc-lib2'),
         'nestsh/action.yml': comp('nestsh', 'actions/setup-node@v4').replace('with: {k: "${{ inputs.k }}.n0"}', 'if: false'),
         'selfd/action.yml': comp('selfd', '$/say'), 'selfl/action.yml': comp('selfl', './say')}
    f.update(calc(good))
    f.update(lint(not good))
    return f


def lock(files, deps):
    s = "version: 'v0.0.3'\nworkflows:\n"
    for p, ds in files.items():
        s += f"    '{p}':" + (' []\n' if not ds else '\n' + ''.join(f"        - '{x}'\n" for x in ds))
    s += 'dependencies:' + ('\n' if deps else ' {}\n')
    for k, (sha, o, r) in deps.items():
        s += f"    '{k}':\n        ref: '{k.split('@', 1)[1]}'\n        commit: 'sha1-{sha}'\n        owner_id: {o}\n        repo_id: {r}\n"
    return s


CALLED = '''
    on: workflow_call
    jobs:
      c:
        runs-on: ubuntu-latest
        steps:
          - run: echo "DIFF::called.start=1"
          - uses: sankalphs/lci-difftest/say@fx/pc-lib1
            with: {k: called.say1}
          - if: always()
            run: echo "DIFF::called.end=1"
    '''


def lib2(v, sha_a):
    dep = f'{R}@fx/pc-lib1'
    f = {'say/action.yml': say(v), 'nest/action.yml': comp('nest', '$/say', f'{R}/say@fx/pc-lib1'),
         '.github/workflows/pc-called-lock.yml': d(CALLED), '.github/workflows/pc-called-nolock.yml': d(CALLED),
         '.github/workflows/pc-called-nopin.yml': d(CALLED).replace('fx/pc-lib1', 'fx/pc-lib2'),
         '.github/workflows/pc-called-self.yml': d('''
            on: workflow_call
            jobs:
              s:
                runs-on: ubuntu-latest
                steps:
                  - id: s
                    uses: $/say
                    with: {k: cself.say}
                  - if: always()
                    run: echo "DIFF::cself.outcome=${{ steps.s.outcome }}"
              deep:
                uses: $/.github/workflows/pc-called-leaf.yml
            '''),
         '.github/workflows/pc-called-leaf.yml': d('''
            on: workflow_call
            jobs:
              leaf:
                runs-on: ubuntu-latest
                steps:
                  - run: echo "DIFF::leaf=VER"
            ''').replace('VER', v),
         '.github/workflows/actions.lock': lock({'.github/workflows/pc-called-lock.yml': [dep], '.github/workflows/pc-called-nopin.yml': []},
                                                {dep: (sha_a, 140191187, 1485655976)})}
    return f


NODE = 'name: x\nruns:\n  using: node24\n  main: main.js\n'
C1 = 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: "echo DIFF::inner=ran"}\n'


def lib3():
    f = {
        'badyml/action.yml': 'name: x\nruns:\n  using: composite\n  steps: [\n',
        'empty/action.yml': '',
        'scalar/action.yml': 'hello\n',
        'seq/action.yml': '- a\n',
        'noruns/action.yml': 'name: x\ndescription: y\n',
        'nousing/action.yml': 'name: x\nruns:\n  main: main.js\n',
        'emptyusing/action.yml': "name: x\nruns:\n  using: ''\n  main: main.js\n",
        'nomain/action.yml': 'name: x\nruns:\n  using: node24\n',
        'nosteps/action.yml': 'name: x\nruns:\n  using: composite\n',
        'emptysteps/action.yml': 'name: x\nruns:\n  using: composite\n  steps: []\n',
        'noshell/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - run: echo hi\n',
        'badexpr/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: echo hi, if: "nofunc()"}\n',
        'rootkey/action.yml': C1 + 'zzz: 1\n',
        'runskey/action.yml': NODE + '  zzz: 1\n',
        'stepkey/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: echo hi, timeout-minutes: 1}\n',
        'flowcolon/action.yml': 'name: x\nruns:\n  using: composite\n  steps:\n    - {shell: bash, run: echo DIFF::flow=a:b}\n',
        'dupkey/action.yml': C1 + 'name: y\n',
        'missmain/action.yml': NODE,
        'missmain/README': 'no main.js here\n',
        'misspost/action.yml': NODE + '  post: gone.js\n',
        'misspre/action.yml': NODE + '  pre: gone.js\n',
        'prefail/action.yml': NODE + '  pre: prefail.js\n  post: post.js\n',
        'postfail/action.yml': NODE + '  post: postfail.js\n',
        'node99/action.yml': 'name: x\nruns:\n  using: node99\n  main: main.js\n',
        'ok/action.yml': NODE + '  post: post.js\n',
    }
    for x in ('misspost', 'misspre', 'prefail', 'postfail', 'node99', 'ok', 'runskey'):
        f[x + '/main.js'] = f"console.log('DIFF::{x}.main=ran');\n"
        f[x + '/post.js'] = "console.log('post ran');\n"
    f['prefail/prefail.js'] = "console.log('pre ran'); process.exit(3);\n"
    f['postfail/postfail.js'] = "console.log('post ran'); process.exit(4);\n"
    for x in ('badyml', 'missmain', 'node99', 'noruns', 'badexpr', 'empty', 'noshell', 'nosteps', 'misspre', 'prefail'):
        f[f'n-{x}/action.yml'] = comp('n-' + x, f'{R}/{x}@fx/pc-lib3').replace('      with: {k: "${{ inputs.k }}.n0"}\n', '')
    f['n-iff-badyml/action.yml'] = f['n-badyml/action.yml'].rstrip('\n') + '\n      if: false\n'
    f['n-iff-node99/action.yml'] = f['n-node99/action.yml'].rstrip('\n') + '\n      if: false\n'
    return f


def lib4(v):
    ctx = d('''
        name: ctx
        inputs:
          k: {default: ctx}
        runs:
          using: composite
          steps:
            - shell: bash
              env: {R: "${{ github.action_ref }}", P: "${{ github.action_repository }}"}
              run: |
                echo "DIFF::${{ inputs.k }}.ver=VER"
                echo "DIFF::${{ inputs.k }}.ref=$R"
                echo "DIFF::${{ inputs.k }}.repo=$P"
                echo "DIFF::${{ inputs.k }}.path=$(echo "$GITHUB_ACTION_PATH" | grep -c 'fx/pc-lib4')"
        ''').replace('VER', v)
    node = "console.log('DIFF::node.ref=' + process.env.GITHUB_ACTION_REF + '|' + process.env.GITHUB_ACTION_REPOSITORY + '|VER');\n".replace('VER', v)
    return {'ctx/action.yml': ctx, 'node/action.yml': NODE, 'node/main.js': node}


def git(tmp, *a, inp=None, env=None):
    return subprocess.run(['git', '-C', tmp, *a], check=True, input=inp, capture_output=True, text=True, env=env).stdout.strip()


def branch(tmp, name, trees):
    parent, shas = None, []
    for i, files in enumerate(trees):
        git(tmp, 'read-tree', '--empty')
        for p, c in files.items():
            blob = git(tmp, 'hash-object', '-w', '--stdin', inp=c)
            git(tmp, 'update-index', '--add', '--cacheinfo', f'100644,{blob},{p}')
        tree = git(tmp, 'write-tree')
        dt = f'2026-12-23T0{i}:00:00Z'
        env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid', GIT_COMMITTER_NAME='difftest',
                   GIT_COMMITTER_EMAIL='difftest@example.invalid', GIT_AUTHOR_DATE=dt, GIT_COMMITTER_DATE=dt)
        parent = git(tmp, 'commit-tree', tree, '-m', f'{name} {i}', *(['-p', parent] if parent else []), env=env)
        shas.append(parent)
    git(tmp, 'update-ref', 'refs/heads/' + name, parent)
    if '--dry' not in sys.argv:
        subprocess.run(['git', '-C', tmp, 'push', '-q', '--force', URL, name], check=True)
    return shas


if __name__ == '__main__':
    tmp = tempfile.mkdtemp(prefix='pclib-')
    git(tmp, 'init', '-q')
    a, b = branch(tmp, 'fx/pc-lib1', [lib1('A', True), lib1('B', False)])
    c, dd = branch(tmp, 'fx/pc-lib2', [lib2('C', a), lib2('D', a)])
    e, = branch(tmp, 'fx/pc-lib3', [lib3()])
    f, g = branch(tmp, 'fx/pc-lib4', [lib4('F'), lib4('G')])
    refs = dict(A=a, B=b, C=c, D=dd, E=e, F=f, G=g)
    json.dump(refs, open(os.path.join(ROOT, 'findings', 'pc_refs.json'), 'w'), indent=1)
    print(refs)
