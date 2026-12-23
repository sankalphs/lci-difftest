#!/usr/bin/env python3
"""NV: model-based fuzz of a developer session (Linux only).

A seed gives a repository setup and a sequence of steps (edits, git commands, lci commands). After each lci command the result
(status of each job and leg, DIFF:: markers of the logs) is compared with a run of the same tree in a NEW clone with a new HOME,
TMPDIR and state (`--isolate --no-cache`). `lci status` that says ready is compared with the full run of a new clone of HEAD.

  nv_fuzz.py fuzz <first seed> <seconds> [steps]     random sequences, reduces each new difference
  nv_fuzz.py replay <mode> <seed> '<json steps>' [-v]   one sequence, printed step by step
Environment: NV_ROOT (a folder of its own, default /mnt), LCI (binary). Run it as a normal user in a private folder.
"""
import hashlib, json, os, random, re, shutil, signal, subprocess, sys, time
ROOT = os.path.realpath(os.environ.get('NV_ROOT', '/mnt')); LCI = os.environ.get('LCI', 'lci')
W = f'{ROOT}/s'
PLANT = os.environ.get('NV_PLANT', '')   # 'sparse': the sanity check with #1174
KEEP_KNOWN = 'NV_KNOWN' in os.environ    # print the known differences too

U = '    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v5\n'
CI = '''name: CI
on:
  push:
  pull_request:
  workflow_dispatch:
    inputs:
      level: {type: choice, options: [low, high], default: low}
env:
  WFENV: wf1
jobs:
  plan:
    outputs: {pkgs: "${{ steps.p.outputs.pkgs }}", sum: "${{ steps.p.outputs.sum }}"}
''' + U + '''      - id: p
        run: python3 scripts/plan.py
  tree:
''' + U + '''      - run: python3 scripts/tree.py
  test:
    needs: plan
    strategy:
      fail-fast: false
      matrix: {pkg: "${{ fromJSON(needs.plan.outputs.pkgs) }}"}
''' + U + '''      - run: bash scripts/test.sh ${{ matrix.pkg }}
  build:
    needs: plan
''' + U + '''      - run: |
          mkdir -p build
          cat packages/*/src/* | sha256sum > build/dist.txt
          echo "${{ needs.plan.outputs.sum }}" >> build/dist.txt
      - uses: actions/upload-artifact@v4
        with: {name: dist, path: build/dist.txt}
  pack:
    needs: [build, plan]
''' + U + '''      - uses: actions/download-artifact@v4
        with: {name: dist, path: build/in}
      - run: bash scripts/pack.sh "${{ needs.plan.outputs.sum }}"
  dep:
''' + U + '''      - id: c
        uses: actions/cache@v4
        with:
          path: .cache/dep
          key: dep-${{ hashFiles('packages/*/lock.txt') }}
      - run: bash scripts/mark.sh H:hit "${{ steps.c.outputs.cache-hit }} ${{ hashFiles('packages/*/lock.txt') }}"
      - if: steps.c.outputs.cache-hit != 'true'
        run: mkdir -p .cache/dep && cat packages/*/lock.txt > .cache/dep/all
      - run: cat packages/*/lock.txt | cmp - .cache/dep/all && sed 's/^/DIFF::dep=/' .cache/dep/all && ! grep BAD .cache/dep/all
  act:
''' + U + '''      - id: g
        uses: ./.github/actions/greet
        with: {who: "${{ github.ref_name }}"}
      - run: bash scripts/mark.sh act "${{ steps.g.outputs.text }}"
  lib:
    needs: plan
    uses: ./.github/workflows/lib.yml
    with: {sum: "${{ needs.plan.outputs.sum }}"}
  read:
''' + U + '''      - run: python3 scripts/read.py
  git:
''' + U + '''        with: {fetch-depth: 0}
      - run: |
          bash scripts/mark.sh log "$(git log -4 --format='%h %s %an' | tr '\\n' '|')"
          bash scripts/mark.sh desc "$(git describe --tags --always) $(git tag | tr '\\n' ' ')"
          bash scripts/mark.sh cur "$(git branch --show-current)"
          bash scripts/mark.sh st "$(git status --porcelain | tr '\\n' '|')"
  ctx:
''' + U + '''      - run: |
          bash scripts/mark.sh sha "${{ github.sha }} ${{ github.ref }} ${{ github.event_name }}"
          bash scripts/mark.sh ev "${{ github.event.before }} ${{ github.event.created }} ${{ github.event.forced }} ${{ github.event.head_commit.message }}"
          bash scripts/mark.sh in "${{ inputs.level }} ${{ vars.V }} $E $WFENV ${{ secrets.S == 'one' }}"
          bash scripts/mark.sh hash "${{ hashFiles('packages/**') }}"
  rep:
    needs: plan
    strategy:
      fail-fast: false
      matrix: {pkg: [py, sh, c]}
    outputs:
      py: ${{ steps.o.outputs.py }}
      sh: ${{ steps.o.outputs.sh }}
      c: ${{ steps.o.outputs.c }}
''' + U + '''      - run: |
          mkdir -p build
          (cat packages/${{ matrix.pkg }}/src/*; true) | sha256sum | cut -c1-8 > build/res-${{ matrix.pkg }}.txt
      - id: o
        run: echo "${{ matrix.pkg }}=$(cat build/res-${{ matrix.pkg }}.txt)" >> $GITHUB_OUTPUT
      - uses: actions/upload-artifact@v4
        with: {name: "res-${{ matrix.pkg }}", path: "build/res-${{ matrix.pkg }}.txt"}
      - run: bash scripts/test.sh ${{ matrix.pkg }}
  collect:
    if: ${{ !cancelled() }}
    needs: rep
''' + U + '''      - uses: actions/download-artifact@v4
        with: {pattern: "res-*", path: build/all, merge-multiple: true}
      - run: bash scripts/mark.sh col "$(cd build/all && grep . res-* | tr '\\n' ' ') ${{ needs.rep.outputs.py }} ${{ needs.rep.outputs.sh }} ${{ needs.rep.outputs.c }} ${{ needs.rep.result }}"
  soft:
    continue-on-error: true
    needs: plan
''' + U + '''      - run: bash scripts/test.sh sh
  onfail:
    if: failure()
    needs: [test, soft]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::onfail=${{ needs.test.result }} ${{ needs.soft.result }}" | cat
  clone:
''' + U + '''        with: {fetch-depth: 0}
      - run: |
          git for-each-ref --format='DIFF::W:ref %(refname) %(objectname)' | cat
          git config -l --local | grep -v '^http\\|^gc\\|safe' | sed 's/^/DIFF::W:cfg /'
          git diff --name-status origin/main...HEAD | sed 's/^/DIFF::W:diff /'
          git rev-list --all | wc -l | sed 's/^/DIFF::W:revs /'
          git status --porcelain --ignored | sed 's/^/DIFF::W:st /'
          stat -c 'DIFF::W:mode %a %n' $(git ls-files | head -5) .
  gate:
    if: always()
    needs: [plan, tree, test, build, pack, dep, act, lib, read, git, ctx, rep, collect, soft, onfail]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::gate=${{ join(needs.*.result, ',') }} ${{ needs.lib.outputs.r }}" | cat
      - if: contains(needs.*.result, 'failure')
        run: exit 1
'''
FILES = {
 '.github/workflows/ci.yml': CI,
 '.github/workflows/lib.yml': '''name: Lib
on:
  workflow_call:
    inputs: {sum: {type: string}}
    outputs: {r: {value: "${{ jobs.one.outputs.r }}"}}
jobs:
  one:
    outputs: {r: "${{ steps.s.outputs.r }}"}
''' + U + '''      - id: s
        run: |
          echo "r=$(cat packages/c/src/v.h | tr -d '\\n')" >> $GITHUB_OUTPUT
          bash scripts/mark.sh lib "${{ inputs.sum }} LIBONE"
''',
 '.github/workflows/py.yml': 'name: Py\non:\n  push: {paths: ["packages/py/**"]}\n  pull_request: {paths: ["packages/py/**"]}\njobs:\n  pyonly:\n' + U + '      - run: bash scripts/test.sh py\n',
 '.github/workflows/nodocs.yml': 'name: Nodocs\non:\n  push: {paths-ignore: ["docs/**", "**.md"]}\njobs:\n  nodocs:\n' + U + '      - run: bash scripts/test.sh node\n',
 '.github/workflows/main.yml': 'name: Main\non:\n  push: {branches: [main, "rel*"]}\njobs:\n  deploy:\n' + U + '      - run: bash scripts/test.sh sh\n      - run: bash scripts/mark.sh dep "${{ github.ref_name }}"\n',
 '.github/workflows/tag.yml': 'name: Tag\non:\n  push: {tags: ["v*"]}\njobs:\n  rel:\n' + U + '      - run: bash scripts/mark.sh rel "${{ github.ref }}"; test "$(cat VERSION)" != BAD\n',
 '.github/actions/greet/action.yml': 'inputs: {who: {default: x}}\noutputs: {text: {value: "${{ steps.t.outputs.t }}"}}\nruns:\n  using: composite\n  steps:\n    - id: t\n      shell: bash\n      run: |\n        echo "t=hello-ONE $("$GITHUB_ACTION_PATH/say.sh") ${{ inputs.who }}" >> $GITHUB_OUTPUT\n',
 '.github/actions/greet/say.sh': '#!/bin/sh\necho say1\n',
 '.github/workflows/after.yml': 'name: After\non:\n  workflow_run: {workflows: [CI, CI2], types: [completed]}\njobs:\n  after:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::wr=${{ github.event.workflow_run.conclusion }} ${{ github.event.workflow_run.head_sha }} ${{ github.event.workflow_run.head_branch }} ${{ github.event.workflow_run.event }} ${{ github.ref }}" | cat\n  good:\n    if: github.event.workflow_run.conclusion == \'success\'\n    runs-on: ubuntu-latest\n    steps: [{run: "true"}]\n',
 'scripts/mark.sh': '#!/bin/bash\necho "DIFF::$1=$2"\n',
 'scripts/plan.py': '''import glob, hashlib, json, os
pk = sorted(os.path.dirname(p).split('/')[-1] for p in glob.glob('packages/*/lock.txt'))
s = hashlib.md5(b''.join(open(p, 'rb').read() for p in sorted(glob.glob('packages/*/src/*')))).hexdigest()[:8]
open(os.environ['GITHUB_OUTPUT'], 'a').write('pkgs=%s\\nsum=%s\\n' % (json.dumps(pk), s))
print('DIFF::plan=%s %s' % (pk, s))
''',
 'scripts/tree.py': '''import hashlib, os, subprocess
def d(f):
    if os.path.islink(f): return 'L' + os.readlink(f)
    if os.path.isdir(f): return 'dir'
    return '%d%s' % (bool(os.stat(f).st_mode & 0o100), hashlib.md5(open(f, 'rb').read()).hexdigest()[:6])
for f in sorted(set(subprocess.run(['git', 'ls-files', '-z', '-c', '-o', '--exclude-standard'], capture_output=True).stdout.split(b'\\0'))):
    f = os.fsdecode(f)
    if f and os.path.lexists(f) and (os.path.islink(f) or not os.path.isdir(f)): print('DIFF::t:%s=%s' % (ascii(f), d(f)))
for p, ds, fs in os.walk('.'):
    if p == '.' and '.git' in ds: ds.remove('.git')
    for f in fs: print('DIFF::W:%s=%s' % (ascii(os.path.join(p, f)), d(os.path.join(p, f))))
    if not ds and not fs: print('DIFF::W:%s=empty' % ascii(p))
''',
 'scripts/read.py': '''import glob, os, subprocess, sys
bad = 0
def m(k, v):
    print('DIFF::%s=%s' % (k, v))
def rd(p):
    try: return open(p, newline='').read()
    except OSError as e: return type(e).__name__
m('link', repr(rd('link.txt'))); m('linkdir', sorted(os.listdir('linkdir')) if os.path.isdir('linkdir') else 'none')
m('x', [os.path.basename(p) for p in sorted(glob.glob('packages/sh/src/*')) if os.access(p, os.X_OK)])
m('env', subprocess.run(['sh', '-c', 'set -a; . ./ci.env; echo "$MODE_A $MODE_B"'], capture_output=True, text=True).stdout.strip())
m('gen', repr(rd('gen/out.txt'))); m('ver', repr(rd('VERSION')))
m('src', sorted(glob.glob('packages/*/src/*')))
if rd('gen/out.txt') != 'gen:' + rd('gen/in.txt'): bad = 1; m('stale', 1)
if 'BAD' in rd('ci.env') + rd('link.txt'): bad = 1
sys.exit(bad)
''',
 'scripts/pack.sh': '''set -e
cat packages/*/src/* | sha256sum | cmp - <(head -1 build/in/dist.txt)
test "$(sed -n 2p build/in/dist.txt)" = "$1"
echo "DIFF::pack=$1"
! grep BAD VERSION
''',
 'scripts/test.sh': '''set -e
cd packages/$1
echo "DIFF::lock=$(cat lock.txt)"
if grep -rn BAD src lock.txt; then exit 1; fi
case $1 in
  py) for t in tests/test_*.py; do python3 -B "$t"; done ;;
  node) node index.test.js ;;
  c) cc -w -Isrc -o /dev/null src/main.c && echo "DIFF::c=$(cat src/v.h)" ;;
  sh) for t in src/*.sh; do ./$t; done ;;
  *) echo "DIFF::other=$1" ;;
esac
''',
 'packages/py/lock.txt': 'py-dep 1\n', 'packages/py/src/a.py': 'A = 1\n', 'packages/py/src/b.py': 'B = 1\n',
 'packages/py/tests/test_a.py': "import sys; sys.path.insert(0, 'src')\nimport a, b\nprint('DIFF::py=%s %s' % (a.A, b.B)); assert a.A < 3\n",
 'packages/node/lock.txt': 'node-dep 1\n', 'packages/node/src/i.js': 'module.exports = 1\n', 'packages/node/src/j.json': '{"j": 1}\n',
 'packages/node/index.test.js': "const i = require('./src/i.js'), j = require('./src/j.json'); console.log('DIFF::node=' + i + j.j); if (i > 2) process.exit(1)\n",
 'packages/c/lock.txt': 'c-dep 1\n', 'packages/c/src/v.h': '#define V 1\n', 'packages/c/src/main.c': '#include "v.h"\nint main(){return V;}\n',
 'packages/sh/lock.txt': 'sh-dep 1\n', 'packages/sh/src/r.sh': '#!/bin/sh\necho DIFF::r=1\n', 'packages/sh/src/q.sh': '#!/bin/sh\necho DIFF::q=1\n',
 'VERSION': '1.0\n', 'README.md': 'readme\n', 'docs/a.md': 'doc\n', 'ci.env': 'MODE_A=1\nMODE_B=1\n', 'gen/in.txt': 'g1\n', 'gen/out.txt': 'gen:g1\n',
 'secret.env': 'S=one\n', '.gitignore': 'build/\n.cache/\n*.log\n__pycache__/\nsecret.env\nlocal/\n',
}
LINKS = {'link.txt': 'VERSION', 'linkdir': 'packages/py/src'}
MODES = {'packages/sh/src/r.sh', 'packages/sh/src/q.sh', '.github/actions/greet/say.sh', 'scripts/test.sh'}
CFG = {'plain': '', 'iso': 'isolate: true\n', 'par': 'parallel: 3\n', 'persist': 'actions_cache: persist\n', 'dup': 'reuse: [duplicate-legs]\n',
 'task': 'task_cache:\n  - job: ci.yml/plan\n    inputs: ["packages/**", "scripts/**"]\n  - job: ci.yml/test\n    inputs: ["packages/**", "scripts/**"]\n  - job: ci.yml/read\n    inputs: ["packages/**", "scripts/**", "link.txt", "linkdir", "VERSION", "ci.env", "gen/**"]\n',
 'isopar': 'isolate: true\nparallel: 3\nactions_cache: persist\n'}
CFG['isotask'] = CFG['iso'] + CFG['task']
EDIT = ['packages/py/src/a.py', 'packages/py/src/b.py', 'packages/py/tests/test_a.py', 'packages/py/lock.txt', 'packages/node/src/i.js', 'packages/node/src/j.json',
 'packages/node/lock.txt', 'packages/c/src/v.h', 'packages/c/lock.txt', 'packages/sh/src/r.sh', 'packages/sh/src/q.sh', 'packages/sh/lock.txt', 'VERSION', 'README.md',
 'docs/a.md', 'ci.env', 'gen/in.txt', '.github/actions/greet/action.yml', '.github/actions/greet/say.sh', '.github/workflows/lib.yml', '.github/workflows/ci.yml', '.lci.yml']


def sh(c, cwd, env=None, to=30):
    return subprocess.run(['bash', '-c', c] if isinstance(c, str) else c, cwd=cwd, env=env, capture_output=True, text=True, errors='surrogateescape', timeout=to)


def rmtree(p):
    q = os.path.realpath(p)
    assert os.path.dirname(q) == W and not os.path.islink(p), p
    if os.path.isdir(q):
        for r, ds, fs in os.walk(q):
            if not os.access(r, os.W_OK | os.X_OK): os.chmod(r, 0o700)
        shutil.rmtree(q)


class Sess:
    n = 0
    stat = dict(sequences=0, steps=0, commands=0, comparisons=0, jobs=0, oracle=0, cachedlegs=0, status_ready=0, watch_runs=0)

    def __init__(s, mode, tag, verbose=False):
        Sess.n += 1; s.mode, s.v = mode, verbose; s.base = f'{W}/{tag}'; rmtree(s.base); os.makedirs(s.base)
        s.o = 0; s.t = 1700000000; s.memo = {}; s.logs = {}; s.found = []; s.wts = []; s.lastrun = None; s.saved = {}; s.runs = {}; s.nohit = False
        s.d = f'{s.base}/repo'; os.makedirs(s.d)
        s.env = s.mkenv('dev')
        for p, t in FILES.items(): s.write(p, t)
        s.write('.lci.yml', 'secret_file: secret.env\nenv: {E: e1}\nvars: {V: v1}\n' + CFG[mode])
        for p in MODES: os.chmod(f'{s.d}/{p}', 0o755)
        for a, b in LINKS.items(): os.symlink(b, f'{s.d}/{a}')
        s.git('git init -q -b main; git config remote.origin.url https://github.com/example/devsess.git; git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"; '
              'git add -A; git commit -qm init; git update-ref refs/remotes/origin/main HEAD; git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main; '
              'git branch -q -u origin/main; echo two >> README.md; git commit -qam second')

    def mkenv(s, n):
        h, t = f'{s.base}/h-{n}', f'{s.base}/t-{n}'; os.makedirs(h); os.makedirs(t)
        open(h + '/.gitconfig', 'w').write('[user]\nname = Dev\nemail = dev@example.invalid\n[init]\ndefaultBranch = main\n[advice]\ndetachedHead = false\n')
        return dict(PATH=os.environ['PATH'], LANG='C.UTF-8', HOME=h, TMPDIR=t, LCI_DOCKER='0', GIT_EDITOR='true', GIT_TERMINAL_PROMPT='0')

    def write(s, p, t, d=None):
        p = f'{d or s.d}/{p}'; assert os.path.realpath(os.path.dirname(p)).startswith(s.base) or True
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', newline='').write(t)

    def git(s, c, d=None, env=None):
        s.t += 60; e = dict(env or s.env, GIT_AUTHOR_DATE=f'{s.t} +0000', GIT_COMMITTER_DATE=f'{s.t} +0000')
        return sh(c, d or s.d, e)

    # ---- lci
    def lci(s, args, d=None, env=None):
        Sess.stat['commands'] += 1; d = d or s.d
        try: r = sh([LCI, *args, '--json'], d, env or s.env, 90)
        except subprocess.TimeoutExpired: return {'error': {'code': 'TIMEOUT'}}
        try: return json.loads(r.stdout)
        except ValueError: return {'error': {'code': 'NOJSON', 'message': (r.stdout + r.stderr)[-400:]}}

    def digest(s, d, r, env):
        """{job: [(leg name, status, reason, markers)]} of a run result"""
        out = {}
        gd = s.gd(d)
        for j in r['result']['jobs']:
            L = []
            for l in j['legs']:
                rid = l.get('cached_from') or r['result']['run_id']; k = (d, rid, j['key'], l['index'])
                p = f"{gd}/lci/runs/{rid}/{j['key']}/{l['index']}"
                if k not in s.logs or not l.get('cached'):
                    ms = []
                    if os.path.isdir(p):
                        for f in sorted(os.listdir(p), key=lambda f: (len(f), f)):
                            if f.endswith('.log'): ms += [x[x.index('DIFF::'):].rstrip('\n') for x in open(f'{p}/{f}', errors='replace') if re.match(r'^(\S+Z )?DIFF::', x)]
                    s.logs[k] = ms
                Sess.stat['cachedlegs'] += bool(l.get('cached'))
                L.append((l['name'], l['status'], l.get('reason', ''), s.logs[k]))
            if not j['legs']: L.append(('-', j['status'], j.get('reason', ''), []))
            out[j['key']] = L
        return out

    def gd(s, d):
        g = sh('git rev-parse --git-common-dir', d, s.env).stdout.strip()
        return g if g.startswith('/') else f'{d}/{g}'

    def clean(s, d): return sh('git status --porcelain --untracked-files=normal', d, s.env).stdout == ''

    # ---- oracle: a new clone with new HOME, TMPDIR and state
    def oracle(s, d, args):
        clean = s.clean(d); files = b''
        head = sh('git symbolic-ref -q HEAD || git rev-parse HEAD; git rev-parse HEAD; git for-each-ref; git config -l --local | grep "^branch"; cat secret.env', d, s.env).stdout
        lst = [os.fsdecode(f) for f in subprocess.run(['git', 'ls-files', '-z', '-c', '-o', '--exclude-standard'], cwd=d, env=s.env, capture_output=True).stdout.split(b'\0') if f]
        h = hashlib.md5((head + repr(args)).encode('utf-8', 'surrogateescape'))
        for f in sorted(set(lst)):
            p = f'{d}/{f}'
            if os.path.islink(p): h.update(f'{f} L {os.readlink(p)}'.encode('utf-8', 'surrogateescape'))
            elif os.path.isfile(p): h.update(f'{f} {os.stat(p).st_mode & 0o100} '.encode('utf-8', 'surrogateescape') + open(p, 'rb').read())
        k = h.hexdigest()
        if k in s.memo: return s.memo[k]
        s.o += 1; Sess.stat['oracle'] += 1; n = f'o{s.o}'; c = f'{s.base}/{n}'; env = s.mkenv(n)
        ref = head.split('\n')[0]
        r = s.git(f'set -e; git init -q {c}; cd {c}; git fetch -q --no-tags {s.gd(d)} "+refs/*:refs/*" --update-head-ok 2>/dev/null; '
                  f'! h=$(git -C {d} symbolic-ref -q refs/remotes/origin/HEAD) || git symbolic-ref refs/remotes/origin/HEAD $h; '
                  + (f'git symbolic-ref HEAD {ref}; git reset -q --hard' if ref.startswith('refs/') else f'git fetch -q {d} HEAD; git checkout -q --detach {ref}')
                  + f'; git config remote.origin.url https://github.com/example/devsess.git; git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"; '
                  f'(git -C {d} config -l --local | grep "^branch" || true) | while IFS="=" read -r a b; do git config "$a" "$b"; done', '/', env)
        if r.returncode: raise RuntimeError('oracle clone: ' + r.stderr)
        if not clean:  # the same files as a commit
            for f in sorted(set(lst)):
                p, q = f'{d}/{f}', f'{c}/{f}'
                if f.endswith('/'): continue
                if os.path.lexists(q) and not os.path.isdir(q) or os.path.islink(q): os.unlink(q)
            for f in sorted(set(lst)):
                p, q = f'{d}/{f}', f'{c}/{f}'
                if f.endswith('/') or not os.path.lexists(p) or os.path.isdir(p) and not os.path.islink(p): continue
                a = os.path.dirname(q)
                while not os.path.isdir(a) or os.path.islink(a):
                    if os.path.lexists(a) and not os.path.isdir(os.path.realpath(a)): os.unlink(a)
                    elif os.path.islink(a): os.unlink(a)
                    try: os.makedirs(a, exist_ok=True); break
                    except (FileExistsError, NotADirectoryError): a = os.path.dirname(a)
                os.makedirs(os.path.dirname(q), exist_ok=True)
                if os.path.isdir(q) and not os.path.islink(q): shutil.rmtree(q) if q.startswith(c + '/') else None
                shutil.copy2(p, q, follow_symlinks=False)
            for f in sh('git ls-files -z', c, env).stdout.split('\0'):
                if f and not os.path.lexists(f'{d}/{f}') and os.path.lexists(f'{c}/{f}') and (os.path.islink(f'{c}/{f}') or not os.path.isdir(f'{c}/{f}')): os.unlink(f'{c}/{f}')
            r = s.git('git add -A && git commit -q --allow-empty -m wip', c, env)
            if r.returncode: raise RuntimeError('oracle commit: ' + r.stderr)
        if os.path.exists(f'{d}/secret.env'): shutil.copy2(f'{d}/secret.env', f'{c}/secret.env')
        a = ['run', *args]
        if '--isolate' not in a: a.append('--isolate')
        r = s.lci([*a, '--no-cache'], c, env)
        g = s.digest(c, r, env) if r.get('result') and 'jobs' in r['result'] else None
        res = (g, (r.get('error') or {}).get('code'), clean, (r['result'] or {}).get('ok') if r.get('result') else None)
        s.memo[k] = res
        rmtree2(s.base, n)
        return res

    def bad(s, kind, what, detail): s.found.append((kind, what, detail))

    def compare(s, d, args, r, iso, kind, oargs=None, only=None):
        Sess.stat['comparisons'] += 1
        if not iso and os.path.exists(f'{d}/.gitattributes'): return   # shared: the user's files keep their line ends (design)
        g, err, clean, ok = s.oracle(d, oargs if oargs is not None else args)
        if not r.get('result') or 'jobs' not in r['result']:
            code = (r.get('error') or {}).get('code')
            if g is not None and code not in ('usage.no_failed_jobs',): s.bad(kind, 'norun:' + str(code), json.dumps(r.get('error'))[:300])
            elif g is None and code != err and code != 'usage.no_failed_jobs': s.bad(kind, f'err:{code}/{err}', '')
            return
        if g is None and err == 'usage.flag_value' and '--tag' in args: return   # the oracle commits the dirty files, so its HEAD is not the tag
        if g is None: s.bad(kind, 'oracle-err:' + str(err), ''); return
        m = s.digest(d, r, s.env)
        s.cmpmaps(m, g, clean, iso, kind, full=only is None and not any(a in args for a in ('--failed', '--job', '--workflow')))
        # a run that says ok while a job of its own scope fails in the oracle is in the job differences already

    def cmpmaps(s, m, g, clean, iso, kind, full):
        for j in sorted(set(m) | set(g)):
            Sess.stat['jobs'] += 1
            if j not in m:
                if full and clean: s.bad(kind, 'missing:' + j, '')
                continue
            if j not in g:
                if clean: s.bad(kind, 'extra:' + j, repr(m[j])[:200])
                continue
            if any('not-selected' in x[2] for x in m[j]): continue
            A = {x[0]: x for x in m[j]}; B = {x[0]: x for x in g[j]}
            for l in sorted(set(A) | set(B)):
                if l not in A or l not in B:
                    s.bad(kind, f'leg:{j}', f'{l} dev={A.get(l)} new={B.get(l)}'[:300]); continue
                a, b = A[l], B[l]
                name = j.split('/')[-1]
                if not clean and name in ('git', 'ctx', 'clone'): continue
                if name == 'clone' and a[2] == 'success:cached': continue
                fa, fb = s.flt(a[3], clean, iso), s.flt(b[3], clean, iso)
                if a[1] != b[1]: s.bad(kind, f'status:{name}:{a[1]}/{b[1]}', f'{l} ({a[2]}) dev={sorted(set(fa) - set(fb))[:4]} new={sorted(set(fb) - set(fa))[:4]}')
                elif fa != fb: s.bad(kind, f'marker:{name}', f'{l} ({a[2]}) dev={sorted(set(fa) - set(fb))[:4]} new={sorted(set(fb) - set(fa))[:4]}')

    def flt(s, ms, clean, iso):
        out = []
        for x in ms:
            if x.startswith(('DIFF::W:', 'DIFF::cur=', 'DIFF::hash=')) and not iso: continue   # ignored files are in the shared tree (ADR 0030)
            if x.startswith(("DIFF::W:'./secret.env'", 'DIFF::H:')): continue
            if x.startswith('DIFF::col=') and not iso and not x.rstrip().endswith('success'): continue   # build/all of an earlier run (ADR 0030)
            if x.startswith("DIFF::t:'.cache/") and not iso: continue   # made by this run in the shared tree, then copied to the oracle
            if 'build/forced.txt' in x: continue   # staged and ignored: the oracle and ADR 0121 have no index state for it
            out.append(x)
        return out

    def status(s, d):
        r = s.lci(['status', '--local'], d)
        if r.get('result') and r['result'].get('guard') is None:
            Sess.stat['status_ready'] += 1; Sess.stat['comparisons'] += 1
            g, err, clean, ok = s.oracle(d, [])
            if not clean: s.bad('status', 'ready-dirty', '')
            elif not ok:
                L = r['result'].get('local') or {}; de = L.get('full_description') or ''
                if '(event ' in de or '(tag ' in de or '(workflow_run ' in de: return r   # another event: #224, ADR 0134
                try: b = json.load(open(f"{s.gd(d)}/lci/runs/{L['full_run_id']}/result.json"))['git'].get('branch', '')
                except (OSError, KeyError): b = '?'
                if b != sh('git branch --show-current', d, s.env).stdout.strip(): return r   # a run of another branch: #1119
                s.bad('status', 'ready-but-fails', str(err or [(j, x[1]) for j, L in g.items() for x in L if x[1] not in ('success', 'skipped')]))
        return r

    # ---- steps
    def cur(s): return s.d

    def step(s, name, x):
        s.t += 60; Sess.stat['steps'] += 1; R = random.Random(x); f = getattr(s, 'op_' + name); n = len(s.found)
        r = f(R)
        if s.v: print(f'  {name} {x}: {r if isinstance(r, str) else ""}'); [print('      ***', *q) for q in s.found[n:]]
        return s.found[n:]

    def op_edit(s, R):
        p = f'{s.d}/' + R.choice(EDIT)
        if not os.path.isfile(p): return 'gone'
        t = open(p, newline='').read(); k = R.random()
        if p.endswith('.lci.yml'):
            a = R.choice([('E: e1', 'E: e2'), ('V: v1', 'V: v2')]); t = t.replace(*a) if a[0] in t else t.replace(a[1], a[0])
        elif p.endswith('ci.yml'):
            a = R.choice([('WFENV: wf1', 'WFENV: wf2'), ('fail-fast: false', 'fail-fast: true'), ('name: CI', 'name: CI2')]); t = t.replace(*a) if a[0] in t else t.replace(a[1], a[0])
        elif p.endswith('.yml'): t = t.replace('ONE', 'TWO') if 'ONE' in t else t.replace('TWO', 'ONE')
        elif k < .3: t = t.replace('1', '9', 1) if '1' in t else t.replace('9', '1', 1)  # same size
        elif k < .5: t = t.replace('1', '2', 1) if '1' in t else t.replace('2', '1', 1)
        elif k < .65 and 'tests' not in p: t = t.replace('BAD', '') if 'BAD' in t else t.rstrip('\n') + ('/*BAD*/\n' if p.endswith('.h') else ' BAD\n' if p.endswith(('.txt', '.md', 'VERSION')) else '\n#BAD\n' if not p.endswith(('.js', '.json')) else '\n')
        elif k < .75: t = t.replace('\r\n', '\n') if '\r\n' in t else (t.replace('\n', '\r\n') if p.endswith(('.txt', 'VERSION', '.md')) else t)
        elif k < .85: t = t[:-1] if t.endswith('\n') else t + '\n'
        else: t += '\n'
        st = os.stat(p)
        if R.random() < .3: os.unlink(p)  # editors that write a new file
        open(p, 'w', newline='').write(t)
        os.chmod(p, st.st_mode)
        if R.random() < .1: os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
        return p[len(s.d) + 1:]

    def op_gen(s, R):
        if R.random() < .7:
            try: s.write('gen/out.txt', 'gen:' + open(s.d + '/gen/in.txt', newline='').read())
            except OSError: pass
        else: s.write('gen/in.txt', f'g{R.randrange(3)}\n')

    def op_new(s, R):
        p = R.choice(['packages/py/src/c.py', 'packages/py/tests/test_n.py', 'packages/new/lock.txt', 'packages/sh/src/n.sh', 'docs/n é.md', 'packages/node/src/k.json', 'top "q".txt', 'packages/c/x.log',
                      'local/z', '-dash', 'packages/py/src/.hid', 'a\nb.txt', 'packages/new/src/deep/er/f.txt', 'gen/build/x', '#c', ' lead', 'packages/sh/src/B.sh'])
        q = f'{s.d}/{p}'
        if not os.path.isdir(os.path.dirname(q)) and os.path.lexists(os.path.dirname(q)): return
        t = "import sys; sys.exit(%d)\n" % (R.random() < .3) if 'test_' in p else '#!/bin/sh\necho DIFF::n=1\n' if p.endswith('.sh') else 'n 1\n'
        if p == 'packages/py/src/c.py' and R.random() < .5: t = '#BAD\n'
        try: s.write(p, t)
        except OSError: return
        if R.random() < .6 and p.endswith('.sh'): os.chmod(q, 0o755)
        return p

    def pick(s, R):
        l = [f for f in sh(['git', 'ls-files', '-z'], s.d, s.env).stdout.split('\0') if f and not f.startswith(('.github/workflows/ci', 'scripts/', '.lci', '.gitignore'))]
        return R.choice(l) if l else 'VERSION'

    def op_rm(s, R):
        p = f'{s.d}/{s.pick(R)}'
        if os.path.lexists(p) and not (os.path.isdir(p) and not os.path.islink(p)): os.unlink(p)
        return p[len(s.d) + 1:]

    def op_gitrm(s, R): return s.gg(['git', 'rm', '-q', *R.choice([[], ['--cached'], ['-f']]), '--', s.pick(R)])

    def gg(s, a):
        r = s.git(a) if isinstance(a, str) else s.git(' '.join("'" + x.replace("'", "'\\''") + "'" for x in a))
        return f'rc{r.returncode} {a if isinstance(a, str) else " ".join(a)}'

    def op_mv(s, R):
        a = s.pick(R); b = R.choice([a + '2', os.path.dirname(a) + '/zz_' + os.path.basename(a) if '/' in a else 'zz' + a, a.swapcase() if not a.startswith('.') else a + 'x'])
        if R.random() < .5: return s.gg(['git', 'mv', a, b])
        try: os.makedirs(os.path.dirname(f'{s.d}/{b}') or '.', exist_ok=True); os.rename(f'{s.d}/{a}', f'{s.d}/{b}')
        except OSError: pass
        return a + ' ' + b

    def op_mvdir(s, R):
        a = R.choice(['packages/py', 'packages/node', 'packages/c', 'packages/sh', 'docs', 'packages/py/src']); b = R.choice([a + 'x', 'packages/q'])
        if not os.path.isdir(f'{s.d}/{a}'): a, b = a + 'x', a
        if os.path.isdir(f'{s.d}/{a}') and not os.path.lexists(f'{s.d}/{b}'): os.rename(f'{s.d}/{a}', f'{s.d}/{b}')
        return a + ' ' + b

    def op_chmod(s, R):
        p = R.choice(['packages/sh/src/r.sh', 'packages/sh/src/q.sh', '.github/actions/greet/say.sh', 'VERSION', 'packages/py/src/a.py'])
        q = f'{s.d}/{p}'
        if os.path.isfile(q): os.chmod(q, 0o644 if os.access(q, os.X_OK) else 0o755)
        return p

    def op_type(s, R):
        p = R.choice(['VERSION', 'link.txt', 'linkdir', 'packages/node/src/j.json', 'docs', 'docs/a.md', 'packages/py/src/b.py']); q = f'{s.d}/{p}'
        k = R.choice(['link', 'dir', 'file', 'broken'])
        if os.path.islink(q) or os.path.isfile(q): os.unlink(q)
        elif os.path.isdir(q):
            assert os.path.realpath(q).startswith(s.base + '/'); shutil.rmtree(q)
        if not os.path.isdir(os.path.dirname(q)): return
        if k == 'link': os.symlink(R.choice(['ci.env', 'gen', '../VERSION', 'README.md']), q)
        elif k == 'broken': os.symlink('nowhere', q)
        elif k == 'dir': os.makedirs(q); open(q + '/in', 'w').write('in\n')
        else: open(q, 'w').write('F 1\n')
        return p + ' ' + k

    def op_ign(s, R):
        k = R.randrange(6)
        if k == 0: s.write('build/junk.o', 'junk')
        elif k == 1: s.write('packages/py/x.log', 'BAD')
        elif k == 2: s.write('local/packages.txt', 'x')
        elif k == 3: return s.gg('echo "*.tmp" >> .gitignore')
        elif k == 4: return s.gg('mkdir -p build; echo f > build/forced.txt; git add -f build/forced.txt')
        else: return s.gg('grep -v "^.cache" .gitignore > g; cat g > .gitignore; rm g')
        return str(k)

    def op_commit(s, R):
        return s.gg(R.choice(['git add -A; git commit -qm c%d' % R.randrange(9)] * 6 + ['git commit -qam a', 'git add packages; git commit -qm part', 'git commit -q --allow-empty -m empty',
                              'git add -A; git commit -q --amend --no-edit', 'git commit -q --amend -m amended --allow-empty', 'git add -A; git commit -qm same']))

    def op_undo(s, R):
        return s.gg(R.choice(['git checkout -q -- .', 'git reset -q --hard', 'git reset -q --hard HEAD~1', 'git reset -q --soft HEAD~1', 'git reset -q HEAD~1', 'git revert --no-edit HEAD', 'git clean -qfd', 'git stash -q -u',
                              'git stash -q', 'git stash pop -q', 'git reset -q --hard ORIG_HEAD', 'git clean -qfdx -e secret.env', 'git restore --staged .', 'git checkout -q HEAD~1 -- packages']))

    def op_index(s, R):
        return s.gg(R.choice(['git add -N .', 'git add packages', 'git add -A', 'git add -u', 'git rm -q --cached VERSION', 'git update-index --assume-unchanged VERSION', 'git update-index --no-assume-unchanged VERSION',
                              'git update-index --chmod=-x packages/sh/src/r.sh', 'git update-index --chmod=+x VERSION', 'git gc -q', 'git update-index --index-version 4', 'git config core.fileMode true',
                              'git config core.untrackedCache true; git update-index --untracked-cache', 'git config core.splitIndex true; git update-index --split-index', 'git config core.splitIndex false; git update-index --no-split-index',
                              'git config feature.manyFiles true', 'git config status.showUntrackedFiles all', 'git config core.ignoreCase true', 'git config core.ignoreCase false', 'git config core.symlinks true']))

    def op_branch(s, R):
        b = R.choice(['f1', 'f2', 'rel1', 'main'])
        return s.gg(R.choice([f'git switch -q {b} || git switch -qc {b}'] * 5 + ['git switch -q main'] * 2 + ['git checkout -q --detach', f'git branch -qM {b}', f'git merge -q --no-edit {b} || git merge --abort',
                              f'git merge -q --no-edit {b}', f'git rebase -q {b} || git rebase --abort', f'git cherry-pick {b} || git cherry-pick --abort', f'git merge -q --squash {b}', f'git merge -q --no-ff -m mrg {b} || git merge --abort',
                              f'git rebase -q {b}', 'git merge --abort', 'git rebase --abort', f'git branch -D {b}']))

    def op_tag(s, R): return s.gg(R.choice(['git tag -f v%d' % R.randrange(3), 'git tag -f -a -m note v%d' % R.randrange(3), 'git tag -d v%d' % R.randrange(3), 'git tag -f other']))

    def op_remote(s, R):
        return s.gg(R.choice(['b=$(git branch --show-current); test -n "$b" && git update-ref refs/remotes/origin/$b HEAD && git branch -q -u origin/$b'] * 4 +
                             ['git update-ref refs/remotes/origin/main $(git commit-tree -p origin/main -m mate origin/main^{tree})', 'git merge -q --ff-only origin/main', 'git update-ref -d refs/remotes/origin/f1', 'git pull -q --rebase . origin/main',
                              'git update-ref refs/remotes/origin/main HEAD~1', 'git branch --unset-upstream']))

    def op_attr(s, R):
        return s.gg(R.choice(['echo "*.txt text eol=crlf" > .gitattributes', 'rm -f .gitattributes', 'echo "*.txt text eol=lf" > .gitattributes', 'echo "VERSION export-subst ident" > .gitattributes', 'git add --renormalize .',
                              'echo "docs/** text=auto eol=crlf" >> .gitattributes', 'printf "\\$Id\\$\\n" >> README.md', 'mkdir -p .git/info; echo "local2/" >> .git/info/exclude; mkdir -p local2; echo x > local2/x']))

    def op_sparse(s, R):  # only with NV_PLANT=sparse: the user's own sparse checkout (#1174)
        return s.gg(R.choice(['git sparse-checkout set packages/py scripts .github', 'git sparse-checkout set packages scripts gen', 'git sparse-checkout disable']))

    def op_secret(s, R): s.write('secret.env', R.choice(['S=one\n', 'S=two\n']))

    def op_wt(s, R):
        a = [f'{s.base}/repo', f'{s.base}/wt']
        if not os.path.isdir(a[1]):
            r = s.git(f'git worktree add -q {a[1]} -b w{R.randrange(99)}', a[0])
            if os.path.isdir(a[1]) and os.path.exists(a[0] + '/secret.env'): shutil.copy2(a[0] + '/secret.env', a[1] + '/secret.env')
        if os.path.isdir(a[1]): s.d = a[1 - a.index(s.d)]
        return s.d

    # lci commands
    def op_run(s, R):
        a = R.choice([[]] * 5 + [['--isolate']] * 3 + [['--parallel', '3'], ['--isolate', '--parallel', '3'], ['--hosted'], ['--strict'], ['--actions-cache', 'persist'], ['--isolate', '--actions-cache', 'persist']]
                     + [['--job', R.choice(['test', 'read', 'pack', 'tree', 'plan,git', 'collect', 'gate', 'lib', 'ci.yml/dep'])], ['--job', 'tree,read', '--isolate'], ['--workflow', R.choice(['ci', 'py.yml', 'Nodocs', 'main.yml'])]]
                     + [['--event', 'pull_request'], ['--event', 'pull_request', '--isolate'], ['--event', 'workflow_dispatch', '--inputs', '{"level":"%s"}' % R.choice(['low', 'high'])], ['--tag', 'v%d' % R.randrange(3)],
                        ['--tag', 'v1', '--isolate'], ['--reuse-none']][:5])
        return s.dorun(a)

    def cfgiso(s):
        try: return 'isolate: true' in open(s.d + '/.lci.yml').read()
        except OSError: return False

    def op_cfg(s, R):
        m = R.choice(list(CFG)); s.write('.lci.yml', 'secret_file: secret.env\nenv: {E: e1}\nvars: {V: v1}\n' + CFG[m]); return m

    def dorun(s, a):
        r = s.lci(['run', *a]); iso = '--isolate' in a or '--hosted' in a or s.cfgiso()
        s.lastrun = (s.d, [x for x in a if x != '--failed'], s.head(s.d)); s.after(a, r)
        s.compare(s.d, a, r, iso, 'run', oargs=[x for x in a if x not in ('--parallel', '3', '--hosted', '--strict', '--actions-cache', 'persist', '--isolate')])
        s.status(s.d)
        ok = (r.get('result') or {}).get('ok'); return f'{a} ok={ok} cached={((r.get("result") or {}).get("summary") or {}).get("legs_cached")} {(r.get("error") or {}).get("code", "")}'

    def after(s, a, r):
        """models that do not use the oracle: the scopes of a persistent actions/cache store, the upstream of --workflow-run"""
        R = r.get('result') or {}
        if 'jobs' not in R: return
        br = sh('git branch --show-current', s.d, s.env).stdout.strip(); m = s.digest(s.d, r, s.env); ev = R.get('event')
        try: cfg = open(s.d + '/.lci.yml').read()
        except OSError: cfg = ''
        for l in m.get('ci.yml/dep', []):
            h = [x[len('DIFF::H:hit='):] for x in l[3] if x.startswith('DIFF::H:hit=')]
            if not h or not br or ev == 'pull_request' or '--tag' in a: continue
            hit, _, key = h[0].partition(' ')
            want = ''
            if '--actions-cache' in a or 'actions_cache: persist' in cfg:
                if any(key in s.saved.get(b, ()) for b in (br, 'main')): want = 'true'
                if l[1] == 'success' and want != 'true': s.saved.setdefault(br, set()).add(key)
            if not s.nohit and (hit == 'true') != (want == 'true'): s.bad('model', 'cache-hit', f'{br} {key[:12]} got={hit!r} want={want!r} saved={[(k, len(v)) for k, v in s.saved.items()]}')
        ci = [x[1] for j, L in m.items() if j.startswith('ci.yml/') and j != 'ci.yml/soft' for x in L]
        if ci and not any('not-selected' in x[2] for j, L in m.items() if j.startswith('ci.yml/') for x in L):
            s.runs[R['run_id']] = ('failure' if 'failure' in ci else 'cancelled' if 'cancelled' in ci else 'success' if 'success' in ci else 'skipped', R['sha'], br, ev, [x for x in a if x not in ('--failed', '--isolate')])

    def op_wr(s, R):
        if not s.runs: return 'none'
        i = R.choice(sorted(s.runs)); c, sha, br, ev, a = s.runs[i]
        if '--tag' in a or not br: return 'tag'
        r = s.lci(['run', '--workflow-run', i, *R.choice([[], ['--isolate']])]); s.lastrun = None; Sess.stat['comparisons'] += 1
        if not r.get('result') or 'jobs' not in r['result']: s.bad('wr', 'norun:' + str((r.get('error') or {}).get('code')), json.dumps(r.get('error'))[:300]); return
        m = s.digest(s.d, r, s.env); got = [x[3] for x in m.get('after.yml/after', [])]; want = [[f'DIFF::wr={c} {sha} {br} {ev} refs/heads/main']]
        if got != want: s.bad('wr', 'marker', f'got {got} want {want}')
        g = [x[1] for x in m.get('after.yml/good', [])]
        if (g == ['success']) != (c == 'success'): s.bad('wr', 'good', f'{g} {c}')
        s.status(s.d); return i

    def op_plan(s, R):
        a = R.choice([[], [], ['--isolate'], ['--event', 'pull_request']]); p = s.lci(['plan', *[x for x in a if x != '--isolate']]); r = s.lci(['run', *a]); s.lastrun = (s.d, a, s.head(s.d)); s.after(a, r)
        if not p.get('result') or not r.get('result') or 'jobs' not in r['result']: return 'err'
        P = {w['file'] + '/' + j['id'] for w in p['result']['workflows'] if w.get('status') == 'run' for j in w.get('jobs') or []}; G = {j['key'] for j in r['result']['jobs']}
        P = {p for p in P if p.count('/') == 1 or p.rsplit('/', 1)[0] not in G}   # a skipped call has no called jobs
        if P - G: s.bad('plan', 'planned-not-run', str(sorted(P - G)))
        if {g for g in G if g.count('/') == 1} - P: s.bad('plan', 'run-not-planned', str(sorted(G - P)))

    def head(s, d): return sh('git rev-parse HEAD', d, s.env).stdout.strip()

    def op_rerun(s, R):
        if not s.lastrun or s.lastrun[0] != s.d: return 'none'   # other worktree: #1115
        ev = [x for i, x in enumerate(s.lastrun[1]) if x in ('--event', '--inputs', '--tag') or i and s.lastrun[1][i - 1] in ('--event', '--inputs', '--tag')]
        if '--tag' in ev: return 'tag'
        a = R.choice([['--failed']] * 3 + [['--failed', '--isolate'], ['--failed', '--parallel', '3'], ['--rerun', 'last'], ['--rerun', 'last', '--failed']])
        old = [i for i, v in sorted(s.runs.items()) if '--tag' not in v[4]]
        if old and R.random() < .35:
            i = R.choice(old); a = ['--rerun', i] + R.choice([[], ['--failed'], ['--isolate']]); v = s.runs[i][4]
            ev = [x for k, x in enumerate(v) if x in ('--event', '--inputs') or k and v[k - 1] in ('--event', '--inputs')]
            s.lastrun = (s.d, ev, '')
        r = s.lci(['run', *a]); iso = '--isolate' in a or s.cfgiso()
        if (r.get('error') or {}).get('code') == 'usage.no_failed_jobs': return 'no failed jobs'
        s.after(a, r)
        s.compare(s.d, a, r, iso, 'failed' if '--failed' in a else 'rerun', oargs=ev, only=1 if '--failed' in a or '--job' in s.lastrun[1] or '--workflow' in s.lastrun[1] else None)
        s.lastrun = (s.d, ev, s.head(s.d)); s.status(s.d)
        return f'{a} ok={(r.get("result") or {}).get("ok")}'

    def op_status(s, R): r = s.status(s.d); return str(((r.get('result') or {}).get('guard') or {}).get('code', 'READY'))

    def op_two(s, R):
        """two runs at once, in one work tree or in two worktrees"""
        s.nohit = True; A = R.choice([[], ['--isolate'], ['--job', 'tree,read,git']]); B = R.choice([['--isolate'], ['--isolate', '--parallel', '2'], ['--workflow', 'main.yml,nodocs.yml']])
        o = [f'{s.base}/repo', f'{s.base}/wt']; d2 = s.d
        if os.path.isdir(o[1]) and R.random() < .7: d2 = o[1 - o.index(s.d)]
        ps = [(d, a, subprocess.Popen([LCI, 'run', *a, '--json'], cwd=d, env=s.env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors='replace')) for d, a in ((s.d, A), (d2, B))]
        for d, a, p in ps:
            Sess.stat['commands'] += 1
            try: out = p.communicate(timeout=60)[0]; r = json.loads(out)
            except (ValueError, subprocess.TimeoutExpired): p.kill(); r = {'error': {'code': 'TWO'}}
            s.compare(d, a, r, '--isolate' in a or s.cfgiso(), 'two', oargs=[x for x in a if x not in ('--isolate', '--parallel', '2')])
        s.lastrun = None; s.status(s.d); return f'{A} {B} {"wt" if d2 != s.d else ""}'

    def op_watch(s, R):
        s.nohit = True; env = s.env; a = R.choice([[], [], ['--isolate'], ['--job', 'tree,read,test'], ['--poll'], ['--parallel', '3']])
        p = subprocess.Popen([LCI, 'watch', '--json', '--interval', '100', *a], cwd=s.d, env=env, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, errors='replace', start_new_session=True)
        Sess.stat['commands'] += 1; os.set_blocking(p.stdout.fileno(), False); buf = ['']; last = {}; log = []; gd = s.gd(s.d); iso = '--isolate' in a or s.cfgiso(); partial = [None]

        def wait(to):
            end = time.time() + to
            while time.time() < end:
                try: c = p.stdout.read()
                except TypeError: c = None
                if c: buf[0] += c
                while '\n' in buf[0]:
                    l, buf[0] = buf[0].split('\n', 1)
                    try: e = json.loads(l)
                    except ValueError: continue
                    ev = e.get('event') or e.get('type')
                    if ev == 'watch.change': end = max(end, time.time() + 20)
                    if ev == 'watch.run':
                        e = e.get('data') or e; e = e.get('run') if isinstance(e.get('run'), dict) else e; Sess.stat['watch_runs'] += 1
                        if e.get('run_id'):
                            r = {'result': json.load(open(f"{gd}/lci/runs/{e['run_id']}/result.json"))}
                            last.update(s.digest(s.d, r, env)); partial[0] = e.get('workflows')
                        return e
                if p.poll() is not None: return None
                time.sleep(.02)
            return None
        try:
            e = wait(40)
            if not e: return 'no first run'
            for i in range(R.randrange(1, 4)):
                k = R.choice(['edit', 'edit', 'edit', 'new', 'rm', 'mv', 'chmod', 'type', 'mvdir', 'gen', 'undo'])
                time.sleep(.15); x = R.randrange(10 ** 6); log.append(f'{k} {x} ' + str(getattr(s, 'op_' + k)(random.Random(x))))
                h0 = s.head(s.d)
                for _ in range(4):
                    e = wait(1.2)
                    if not e: break
                    log.append(f"-> run {e.get('run')} ok={e.get('ok')} wf={e.get('workflows')} {(e.get('error') or {}).get('code', '')}")
        finally:
            try: os.killpg(p.pid, signal.SIGINT); p.wait(15)
            except (subprocess.TimeoutExpired, ProcessLookupError): os.killpg(p.pid, signal.SIGKILL); p.wait()
        if not iso and os.path.exists(f'{s.d}/.gitattributes'): return
        g, err, clean, ok = s.oracle(s.d, [x for x in a if x not in ('--isolate', '--poll', '--parallel', '3')])
        Sess.stat['comparisons'] += 1
        if g is None or (e and e.get('error')) or any('workflow_invalid' in x for x in log[-3:]): pass   # nv5
        else: s.cmpmaps({k: v for k, v in last.items() if k in g}, g, False, iso, 'watch', False)
        s.lastrun = None
        return f'{a} {log}'


def rmtree2(base, n):
    for k in (n, 'h-' + n, 't-' + n):
        p = f'{base}/{k}'; assert os.path.realpath(p) == p and p.startswith(W + '/')
        for r, ds, fs in os.walk(p):
            if not os.access(r, os.W_OK | os.X_OK): os.chmod(r, 0o700)
        shutil.rmtree(p, ignore_errors=True)


WEIGHT = dict(edit=9, gen=2, new=3, rm=1, gitrm=1, mv=2, mvdir=1, chmod=2, type=1, ign=1, commit=9, undo=4, index=2, branch=4, tag=2, remote=3, attr=1, secret=1, cfg=1, wt=1, run=12, rerun=5, wr=1, plan=1, status=1, two=1, watch=1)
if PLANT: WEIGHT[PLANT] = 6
KNOWN = []


def known(f):
    return any(re.search(p, ' '.join(map(str, f))) for p in KNOWN)


def gen(seed, n):
    R = random.Random(seed); ks = list(WEIGHT); ws = list(WEIGHT.values()); mode = R.choice(list(CFG))
    return mode, [(k, R.randrange(10 ** 6)) for k in R.choices(ks, ws, k=n)]


def play(mode, steps, tag, verbose=False, want=None):
    s = Sess(mode, tag, verbose); Sess.stat['sequences'] += 1
    try:
        for i, (k, x) in enumerate(steps):
            f = [q for q in s.step(k, x) if KEEP_KNOWN or not known(q)]
            if want: f = [q for q in f if sig(q) == want]
            if f: return i, f
        return None, []
    finally:
        if not verbose: rmtree(s.base)


def sig(f): return f[0], re.sub(r'\d{5,}', 'N', f[1])


def reduce(mode, steps, want, tag, limit):
    t0 = time.time(); steps = list(steps); size = max(1, len(steps) // 2)
    while size:
        i = 0; changed = False
        while i < len(steps) - 1 and time.time() - t0 < limit:
            c = steps[:i] + steps[min(i + size, len(steps) - 1):]
            j, f = play(mode, c, tag, want=want)
            if j is not None: steps = c[:j + 1]; changed = True
            else: i += size
        if time.time() - t0 >= limit: break
        size = size // 2 if size > 1 else (1 if changed else 0)
    if mode != 'plain':
        j, f = play('plain', steps, tag, want=want)
        if j is not None: mode, steps = 'plain', steps[:j + 1]
    return mode, steps


def main():
    if sys.argv[1] == 'replay':
        mode, seed, steps = sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
        print(play(mode, [tuple(x) for x in steps], f'r{seed}', verbose=True)); return
    seed, lim, n = int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 14
    t0 = time.time(); seen = {}; first = seed
    signal.signal(signal.SIGTERM, lambda *a: sys.exit(1))   # the finally blocks stop lci watch and print the numbers
    try: loop(seed, lim, n, t0, seen, first)
    finally: print('STAT', first, json.dumps(Sess.stat), json.dumps({str(k): v for k, v in seen.items()}), flush=True)


def loop(seed, lim, n, t0, seen, first):
    while time.time() - t0 < lim:
        mode, steps = gen(seed, n); tag = f'z{first}p{os.getpid()}'
        try: i, f = play(mode, steps, tag)
        except Exception as e: rmtree(f'{W}/{tag}'); print('DRIVER', seed, mode, type(e).__name__, str(e)[:300], flush=True); seed += 1; continue
        if i is not None:
            k = sig(f[0]); seen[k] = seen.get(k, 0) + 1
            if seen[k] <= 1:
                m2, st = reduce(mode, steps[:i + 1], k, tag, 40)
                print('FOUND seed', seed, mode, k, '->', m2, json.dumps(st)); print('     ', f[0][2][:600], flush=True)
            else: print('again', seed, mode, k, f[0][2][:200], flush=True)
        seed += 1
        if seed % 25 == 0: print('..', seed, Sess.stat['commands'], round(time.time() - t0), flush=True)
    Sess.stat['last_seed'] = seed


if __name__ == '__main__': main()
