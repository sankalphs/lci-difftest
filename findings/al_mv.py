#!/usr/bin/env python3
"""MV: stateful random test of ONE property: `lci status --local` says ready <=> a push of HEAD is green on GitHub.

A seed gives a sequence of operations (git, edits, lci runs of all kinds, signals, two runs at once, an edit in a run). After each
operation the driver asks `lci status --local --json` and compares the answer with
  - the model: which planted bugs the tree of HEAD has (`bad`), checked with `truth` in a clean checkout, and against GitHub
    for the pool of trees (`pool` writes them as fixtures mv-pNN);
  - the last full push run of exactly this state (a refusal must go away after it).
A refusal is also followed: the driver runs the command of the hint (`lci run --json`, commit) and wants ready for a green tree.

  mv_gen.py fuzz <first seed> <count> [-v]     sequences; differences on stdout and in $MV_ROOT/diffs.jsonl
  mv_gen.py replay <seed> [-v]                 one sequence with every step
  mv_gen.py truth <first seed> <count>         sequences, and at the end of each a run in a clean checkout against the model
  mv_gen.py pool <dir>                         the trees of the pool as fixture folders
Environment: MV_ROOT (a folder of its own), LCI, HOME and TMPDIR (private).
"""
import collections, json, os, random, shutil, signal, subprocess, sys, time
ROOT = os.path.realpath(os.environ['MV_ROOT']); LCI = os.environ.get('LCI', 'lci')
V = '-v' in sys.argv
CNT = collections.Counter()

CI = '''name: CI
on:
  push:
  pull_request:
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: ./lint.sh
  unit:
    runs-on: ubuntu-latest
    strategy: {matrix: {n: [1, 2]}}
    steps:
      - uses: actions/checkout@v5
      - run: |
          sleep 0.2
          grep -qx good src/val.txt
          test "$(cat src/ver.txt)" = "$(cat ver.lock)"
  build:
    needs: [lint, unit]
    runs-on: ubuntu-latest
    outputs: {sum: "${{ steps.s.outputs.sum }}"}
    steps:
      - uses: actions/checkout@v5
      - id: s
        run: |
          mkdir -p out && cat src/* > out/all
          echo "sum=$(cat src/ver.txt)" >> "$GITHUB_OUTPUT"
  release:
    needs: build
    if: needs.build.outputs.sum != ''
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: test "${{ needs.build.outputs.sum }}" = "$(cat ver.lock)"
'''
TOOLS = '''name: tools
on:
  push:
    paths: ['tools/**', '.github/workflows/tools.yml']
jobs:
  tool:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: sh tools/t.sh
'''
MISC = '''name: misc
on: [push, workflow_dispatch]
jobs:
  note:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/github-script@v7
        with: {script: "return 1"}
      - run: echo note
  gen:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: |
          echo "%s" > gen.txt
          git diff --exit-code
  manual:
    if: github.event_name != 'push'
    runs-on: ubuntu-latest
    steps:
      - run: echo manual
'''
# toggles of a tree: 0 good, 1 a planted bug
T0 = dict(lint=0, val=0, ver=0, tool=0, gen=0, wf=0)
ACCEPT = 'accept_skips: ["action:actions/github-script"]\n'


def tree_files(t, extra=None, accept=True):
    f = {'.github/workflows/ci.yml': CI, '.github/workflows/tools.yml': TOOLS, '.github/workflows/misc.yml': MISC % 'v1',
         'lint.sh': '#!/bin/sh\necho lint\n', 'src/val.txt': 'bad\n' if t['val'] else 'good\n', 'src/ver.txt': '2\n' if t['ver'] else '1\n', 'ver.lock': '1\n',
         'tools/t.sh': 'exit 3\n' if t['tool'] else 'echo tool\n', 'gen.txt': 'old\n' if t['gen'] else 'v1\n',
         '.gitignore': 'out/\n*.ign\n', 'README.md': 'x\n'}
    if t['wf']:  # an invalid workflow file: its run is red, the other files run
        f['.github/workflows/misc.yml'] = f['.github/workflows/misc.yml'].replace('  gen:\n    runs-on: ubuntu-latest\n', '  gen:\n    runs_on: ubuntu-latest\n')
    if accept:
        f['.lci.yml'] = ACCEPT
    f.update(extra or {})
    return f


def bad(t, tools_run):
    return bool(t['lint'] or t['val'] or t['ver'] or t['gen'] or t['wf'] or (t['tool'] and tools_run))


class S:
    def __init__(s, seed):
        s.seed = seed; s.rnd = random.Random(seed); s.log = []; s.R = f'{ROOT}/s/r'
        if os.path.exists(f'{ROOT}/s'):
            shutil.rmtree(f'{ROOT}/s')
        os.makedirs(s.R); s.n = 0; s.diffs = []; s.last_full = None; s.br = 0
        s.isolate = s.rnd.random() < .5
        s.g('init', '-q', '-b', 'main'); subprocess.run(['git', 'init', '-q', '--bare', f'{ROOT}/s/o.git'], check=True)
        s.g('remote', 'add', 'origin', 'https://github.com/acme/mv.git'); s.g('config', f'url.{ROOT}/s/o.git.insteadOf', 'https://github.com/acme/mv.git')
        s.write(tree_files(T0)); os.chmod(s.R + '/lint.sh', 0o755); s.g('add', '-A'); s.g('commit', '-qm', 'init'); s.g('push', '-q', '-u', 'origin', 'main')
        s.write({'README.md': 'y\n'}); s.g('commit', '-qam', 'start')

    def write(s, files):
        for k, v in files.items():
            p = f'{s.R}/{k}'; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(v)

    def g(s, *a, ok=True, cwd=None):
        p = subprocess.run(['git', *a], cwd=cwd or s.R, capture_output=True, text=True)
        if ok and p.returncode:
            raise RuntimeError(f'git {a}: {p.stderr}')
        return p.stdout if p.returncode == 0 else None

    def lci(s, *a, cwd=None, t=60):
        CNT['lci'] += 1
        p = subprocess.run(['timeout', '-k', '5', str(t), LCI, *a], cwd=cwd or s.R, capture_output=True, text=True, env=s.env())
        try:
            return p.returncode, json.loads(p.stdout)
        except ValueError:
            return p.returncode, {}

    def env(s):
        e = dict(os.environ)
        if getattr(s, 'tz', None):
            e['TZ'] = s.tz
        return e

    # ---- the truth of HEAD, from the committed tree
    def toggles(s, rev='HEAD'):
        show = lambda p: s.g('show', f'{rev}:{p}', ok=False)
        t = {}
        t['val'] = int(show('src/val.txt') != 'good\n')
        t['ver'] = int(show('src/ver.txt') != show('ver.lock'))
        t['tool'] = int((show('tools/t.sh') or 'exit 3').startswith('exit'))
        t['lint'] = int(not (s.g('ls-tree', rev, 'lint.sh') or '').startswith('100755'))
        t['gen'] = int(show('gen.txt') != 'v1\n'); t['wf'] = int('runs_on' in (show('.github/workflows/misc.yml') or ''))
        return t

    def tools_run(s):
        b = (s.g('symbolic-ref', '-q', '--short', 'HEAD', ok=False) or '').strip()
        base = s.g('rev-parse', '-q', '--verify', f'refs/remotes/origin/{b or "main"}', ok=False) or s.g('rev-parse', '-q', '--verify', 'refs/remotes/origin/main', ok=False)
        names = s.g('diff', '--name-only', base.strip(), 'HEAD', ok=False) if base else None
        if not names:
            return True   # unknown: the workflow runs
        return any(n.startswith('tools/') or n.endswith('tools.yml') for n in names.split())

    def dirty(s):
        return bool(s.g('status', '--porcelain').strip())

    def state(s):
        return (s.g('rev-parse', 'HEAD').strip(), (s.g('symbolic-ref', '-q', 'HEAD', ok=False) or '').strip(), s.g('for-each-ref', 'refs/remotes'), s.g('status', '--porcelain'))

    def gap(s):
        return (s.g('show', 'HEAD:.lci.yml', ok=False) or '') != ACCEPT

    # ---- checks
    def status(s):
        rc, e = s.lci('status', '--local', '--json')
        r = e.get('result') or {}
        return (r.get('guard') or {}).get('code') if r else (e.get('error') or {}).get('code'), r, (r.get('guard') or {})

    def diff(s, kind, **kw):
        d = dict(seed=s.seed, kind=kind, ops=s.log[-15:], **kw); s.diffs.append(d); CNT['diff:' + kind] += 1
        open(ROOT + '/diffs.jsonl', 'a').write(json.dumps(d) + '\n'); print('DIFF', json.dumps(d), flush=True)

    def check(s, follow=False):
        CNT['status'] += 1
        code, r, g = s.status()
        t = s.toggles(); red = bad(t, s.tools_run()); loc = r.get('local') or {}; desc = loc.get('full_description') or ''
        lf = s.last_full or {}
        if V:
            print('   ->', code or 'READY', 'truth', 'red' if red else 'green', {k for k in t if t[k]}, 'gap' if s.gap() else '', desc[:90], '|', g.get('message', '')[:110])
        if code is None:
            CNT['ready'] += 1
            if red or s.gap():
                other = lf.get('branch') != s.state()[1] or lf.get('refs') != s.state()[2]
                k = 'ready-red' + (':event' if '(event' in desc or '(tag' in desc or lf.get('event') not in (None, 'push') else ':refs-moved' if other else '')
                s.diff(k, bugs=[k for k in t if t[k]], gap=s.gap(), tools=s.tools_run(), desc=desc, last=lf, isolate=s.isolate)
        else:
            CNT['refused'] += 1
            if lf.get('state') == s.state() and lf.get('ok') and lf.get('event') == 'push' and not s.gap() and not s.dirty() and lf.get('clean'):
                s.diff('refused-after-green', code=code, msg=g.get('message'), last={k: v for k, v in lf.items() if k != 'state'})
            if follow:
                s.follow(code, g, red)
        return code

    def follow(s, code, g, red):
        """the hint of the refusal must lead to ready (green tree) or to run_failed (red tree)"""
        CNT['follow'] += 1
        if code == 'guard.dirty_tree' and s.dirty():
            s.g('add', '-A'); s.g('commit', '-qm', 'follow'); red = bad(s.toggles(), s.tools_run())
        elif code == 'guard.incomplete':
            s.write({'.lci.yml': ACCEPT}); s.g('add', '-A'); s.g('commit', '-qm', 'accept', ok=False); red = bad(s.toggles(), s.tools_run())
        s.run_lci([])
        c2, r2, g2 = s.status()
        if not red and c2 == 'guard.incomplete':
            return
        want = 'guard.run_failed' if red else None
        if c2 != want:
            s.diff('hint-does-not-lead', first=code, hint=g.get('hint'), then=c2, msg=g2.get('message'), want=want, bugs=[k for k, v in s.toggles().items() if v], isolate=s.isolate)

    # ---- lci runs
    def run_lci(s, args, during=None):
        st = s.state(); clean = not s.dirty(); a = ['run', '--json'] + (['--isolate'] if s.isolate and '--hosted' not in args else []) + args
        rc, e = s.lci(*a); r = e.get('result') or {}
        full = bool(r.get('full')); CNT['run'] += 1
        s.log.append(['lci', *args, rc])
        if V:
            print('   lci', args, 'exit', rc, 'full', full, r.get('event'), [(j['key'], j['status'], j.get('reason', '')) for j in r.get('jobs', []) if j['status'] != 'success'], (e.get('error') or {}).get('message', '')[:150])
        if full:
            s.last_full = dict(state=s.state() if s.state() == st else None, ok=bool(r.get('ok')), event=r.get('event'), clean=clean, branch=st[1], refs=st[2], args=args)
        return rc, r

    def signal_run(s, sig, args=()):
        p = subprocess.Popen([LCI, 'run', '--json', '--no-cache', *(['--isolate'] if s.isolate else []), *args], cwd=s.R, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=s.env(), start_new_session=True)
        d = s.rnd.choice([.05, .15, .3, .5, .8]); time.sleep(d)
        try:
            os.kill(p.pid, sig)
        except ProcessLookupError:
            pass
        rc = p.wait(60); time.sleep(.3)
        try:
            os.killpg(p.pid, signal.SIGKILL)   # its own process group only
        except ProcessLookupError:
            pass
        CNT['signal'] += 1; s.log.append(['signal', int(sig), d, list(args), rc])
        if rc in (0, 1):
            s.last_full = None   # it ended before the signal: the answer comes from this run

    # ---- operations
    def op(s):
        r = s.rnd; x = r.random(); o = None
        def commit(m='c'):
            s.g('add', '-A'); s.g('commit', '-qm', m, ok=False)
        def toggle():
            k = r.choice(['val', 'ver', 'tool', 'gen', 'wf', 'lint', 'doc'])
            t = s.toggles() if k != 'doc' else {}
            if k == 'lint':
                m = os.stat(s.R + '/lint.sh').st_mode & 0o100; os.chmod(s.R + '/lint.sh', 0o644 if m else 0o755)
            elif k == 'doc':
                s.write({'README.md': f'{r.random()}\n'})
            else:
                name = {'val': 'src/val.txt', 'ver': 'src/ver.txt', 'tool': 'tools/t.sh', 'gen': 'gen.txt', 'wf': '.github/workflows/misc.yml'}[k]
                nt = dict(T0); nt[k] = 0 if t[k] else 1; s.write({name: tree_files(nt)[name]})
            return k
        names = ['edit-commit'] * 6 + ['edit-dirty'] * 3 + ['fix-all'] * 3 + ['run'] * 9 + ['run-opt'] * 6 + ['partial'] * 3 + ['failed', 'failed', 'rerun', 'amend', 'amend-edit', 'revert', 'empty', 'stash', 'pop', 'branch', 'switch', 'detach',
                 'rebase', 'merge', 'reset', 'untracked', 'ignored', 'accept', 'unaccept', 'int', 'term', 'kill', 'kill', 'run', 'failed', 'edit-in-run', 'edit-in-run', 'commit-in-run', 'commit-in-run', 'worktree', 'clone', 'push', 'tz', 'event', 'tag', 'eventfile', 'discard', 'discard', 'rename']
        o = r.choice(names); s.log.append([o]); CNT['op:' + o] += 1
        if V:
            print('op', o)
        if o == 'edit-commit': s.log[-1].append(toggle()); commit()
        elif o == 'edit-dirty': s.log[-1].append(toggle())
        elif o == 'fix-all':
            s.write(tree_files(T0)); os.chmod(s.R + '/lint.sh', 0o755); commit('fix')
        elif o == 'run': s.run_lci([])
        elif o == 'run-opt': s.run_lci(r.choice([['--no-cache'], ['--parallel', '3'], ['--isolate'], ['--hosted'], ['--require-parity'], ['--os-policy', 'strict'], ['--os-policy', 'all'], ['--strict'], ['--no-cache', '--parallel', '2'], ['--events'][:0]]))
        elif o == 'partial': s.run_lci(r.choice([['--job', 'lint'], ['--job', 'release'], ['--workflow', 'ci.yml'], ['--workflow', 'tools.yml'], ['--job', 'misc.yml/gen'], ['--workflow', 'misc,ci,tools']]))
        elif o == 'failed': s.run_lci(['--failed'])
        elif o == 'rerun': s.run_lci(['--rerun', 'last'] + r.choice([[], ['--failed']]))
        elif o == 'amend': s.g('commit', '-q', '--amend', '--no-edit', '--date', f'2026-01-01T00:00:{r.randrange(60):02d}Z')
        elif o == 'amend-edit': toggle(); s.g('add', '-A'); s.g('commit', '-q', '--amend', '--allow-empty', '-m', 'am')
        elif o == 'revert':
            if s.dirty() or s.g('revert', '--no-edit', 'HEAD', ok=False) is None: s.g('revert', '--abort', ok=False)
        elif o == 'empty': s.g('commit', '-q', '--allow-empty', '-m', 'e')
        elif o == 'stash': s.g('stash', 'push', '-qu', ok=False)
        elif o == 'pop':
            if s.g('stash', 'pop', '-q', ok=False) is None: s.g('checkout', '-q', '-f', 'HEAD', ok=False); s.g('reset', '-q', '--hard')
        elif o == 'branch': s.br += 1; s.g('switch', '-qc', f'b{s.br}')
        elif o == 'switch': s.g('switch', '-q', r.choice(['main'] + [f'b{i}' for i in range(1, s.br + 1)]), ok=False)
        elif o == 'detach': s.g('checkout', '-q', '--detach', ok=False)
        elif o == 'rebase':
            if s.g('rebase', '-q', 'main', ok=False) is None: s.g('rebase', '--abort', ok=False)
        elif o == 'merge':
            if s.g('merge', '-q', r.choice(['main'] + [f'b{i}' for i in range(1, s.br + 1)]), r.choice(['--no-edit', '--ff-only']), ok=False) is None: s.g('merge', '--abort', ok=False)
        elif o == 'reset': s.g('reset', '-q', '--hard', 'HEAD~1', ok=False)
        elif o == 'untracked': s.write({f'new{r.randrange(3)}.txt': 'n\n'})
        elif o == 'ignored': s.write({f'x{r.randrange(3)}.ign': 'n\n'})
        elif o == 'accept': s.write({'.lci.yml': ACCEPT}); commit('acc')
        elif o == 'unaccept': s.write({'.lci.yml': r.choice(['parallel: 2\n', 'accept_skips: []\n', 'skip_jobs: [release]\n', 'accept_skips: ["action:actions/github-script"]\nskip_jobs: [unit]\n'])}); commit('unacc')
        elif o in ('int', 'term', 'kill'): s.signal_run({'int': signal.SIGINT, 'term': signal.SIGTERM, 'kill': signal.SIGKILL}[o])
        elif o in ('two', 'edit-in-run', 'commit-in-run'):
            st = s.state(); clean = not s.dirty()
            p = subprocess.Popen(['timeout', '-k', '5', '60', LCI, 'run', '--json', '--no-cache', *(['--isolate'] if s.isolate else [])], cwd=s.R, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=s.env(), text=True)
            time.sleep(r.choice([.05, .2, .4, .8]))
            if o == 'two':
                s.run_lci(r.choice([[], ['--no-cache'], ['--job', 'lint']]))
            else:
                f = toggle()
                if o == 'commit-in-run': commit('during')
                elif r.random() < .5: time.sleep(.3); s.g('checkout', '-q', '-f', 'HEAD', '--', '.', ok=False); s.log[-1].append('restored')
                s.log[-1].append(f)
            out = p.communicate()[0]
            try: rr = json.loads(out).get('result') or {}
            except ValueError: rr = {}
            if o != 'two': s.last_full = None if s.state() != st or not clean else dict(state=None, ok=rr.get('ok'), event='push', clean=clean, branch=st[1], refs=st[2], args=['during'])
        elif o == 'worktree':
            w = f'{ROOT}/s/wt{len(s.log)}'; s.g('worktree', 'add', '-q', '--detach', w, 'HEAD'); rc, e = s.lci('run', '--json', cwd=w)
            if (e.get('result') or {}).get('full'): s.last_full = dict(state=None, ok=e['result'].get('ok'), event='push', clean=True, branch='(worktree)', refs='', args=['worktree'])
        elif o == 'clone':
            w = f'{ROOT}/s/cl{len(s.log)}'; s.g('clone', '-q', s.R, w); s.lci('run', '--json', cwd=w)
        elif o == 'push': s.g('push', '-qf', 'origin', 'HEAD', ok=False)
        elif o == 'tz': s.tz = r.choice(['Asia/Tokyo', 'America/New_York', None])
        elif o == 'event': s.run_lci(['--event', r.choice(['pull_request', 'workflow_dispatch', 'push'])])
        elif o == 'tag': s.g('tag', '-f', 'v1'); s.run_lci(['--tag', 'v1'])
        elif o == 'eventfile': open(ROOT + '/ev.json', 'w').write('{"ref": "refs/heads/zzz"}'); s.run_lci(['--event', 'push', '--event-file', ROOT + '/ev.json'])
        elif o == 'discard': s.g('checkout', '-q', '-f', 'HEAD'); s.g('clean', '-qfd')
        elif o == 'rename':
            if os.path.exists(s.R + '/README.md') : s.g('mv', '-f', 'README.md', 'READ2.md', ok=False); commit('mv')

    def play(s):
        CNT['sequences'] += 1
        for i in range(s.rnd.randint(5, 15)):
            CNT['ops'] += 1; s.op(); s.check(follow=s.rnd.random() < .12)
        s.check(follow=True)


def truth(seed):
    """play a sequence, then run lci in a clean checkout with the same refs and compare the result with the model"""
    x = S(seed); x.play(); t = x.toggles(); red = bad(t, x.tools_run()); C = f'{ROOT}/s/clean'
    shutil.copytree(x.R + '/.git', C + '/.git', symlinks=True)
    for a in (['worktree', 'prune'], ['reset', '-q', '--hard'], ['clean', '-qfdx']):
        x.g(*a, cwd=C)
    shutil.rmtree(C + '/.git/lci', ignore_errors=True)
    rc, e = x.lci('run', '--json', '--no-cache', cwd=C); CNT['truth'] += 1; CNT['truth-red' if red else 'truth-green'] += 1
    if bool(rc) != red or rc not in (0, 1):
        CNT['truth-diff'] += 1; print('TRUTH', seed, 'rc', rc, 'model', 'red' if red else 'green', t, (e.get('error') or {}).get('message'), flush=True)


def main():
    cmd = sys.argv[1]
    if cmd == 'fuzz':
        a, n = int(sys.argv[2]), int(sys.argv[3])
        for seed in range(a, a + n):
            try:
                S(seed).play()
            except Exception as ex:
                CNT['driver-error'] += 1; print('ERROR', seed, repr(ex)[:300], flush=True)
        print(json.dumps(CNT, sort_keys=True))
    elif cmd == 'replay':
        S(int(sys.argv[2])).play(); print(dict(CNT))
    elif cmd == 'truth':
        for seed in range(int(sys.argv[2]), int(sys.argv[2]) + int(sys.argv[3])):
            truth(seed)
        print(json.dumps(CNT, sort_keys=True))
    elif cmd == 'pool':
        combos = [dict(T0)] + [dict(T0, **{k: 1}) for k in T0] + [dict(T0, **{a: 1, b: 1}) for i, a in enumerate(T0) for b in list(T0)[i + 1:]]
        for i, t in enumerate(combos):
            d = f'{sys.argv[2]}/mv-p{i:02d}'
            for k, v in tree_files(t).items():
                os.makedirs(os.path.dirname(f'{d}/{k}'), exist_ok=True); open(f'{d}/{k}', 'w').write(v)
            json.dump({} if t['lint'] else {'exec': ['lint.sh']}, open(d + '/difftest.json', 'w'))
            print(i, [k for k in t if t[k]], 'red' if bad(t, True) else 'green')


main()
