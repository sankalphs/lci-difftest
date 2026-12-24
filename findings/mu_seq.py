#!/usr/bin/env python3
"""MU sequences: one clone, 5 to 8 runs with edits, faults and other flags between them; each full run is compared with a control run.

mu_seq.py <first seed> <last seed>     control = `lci run --isolate --no-cache` of the same tree in a new clone with a new state and TMPDIR
Env: MU_ROOT (own folder, see mu_gen.py: run it in the private mount namespace), MU_LCI.
"""
import json, os, random, shutil, signal, subprocess, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mu_gen as G  # noqa: E402
MU = G.MU; EXE = os.environ.get('MU_LCI', MU + '/bin/lci')
YML = '''on: push
permissions: {contents: read}
jobs:
  lint:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
      - uses: actions/checkout@v5
      - run: sh -n run.sh && ! grep -n TODO src/*.c && echo "DIFF::n=$(ls | wc -l)"
  build:
    runs-on: ubuntu-latest
    timeout-minutes: 3
    outputs: {ws: '${{ steps.o.outputs.ws }}', v: '${{ steps.o.outputs.v }}'}
    steps:
      - uses: actions/checkout@v5
%(bco)s      - run: make -s && ./build/app > build/out.txt && pwd > build/ws.txt
      - id: o
        run: echo "ws=$PWD" >> "$GITHUB_OUTPUT"; echo "v=$(cat VERSION)" >> "$GITHUB_OUTPUT"
      - uses: actions/upload-artifact@v4
        with: {name: build, path: build}
      - run: echo dirty >> src/main.c; echo left > left.txt; mkdir -p gen; echo g > gen/g.txt; printf '%%s\\n' "$PWD" > src/path.h; chmod 600 VERSION
  test:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 3
    strategy: {fail-fast: false, matrix: {n: [1, 2]}}
    steps:
      - uses: actions/checkout@v5
%(tco)s      - uses: actions/download-artifact@v5
        with: {name: build, path: build}
      - run: |
          echo "DIFF::st=$(git status --porcelain | paste -sd,)"
          echo "DIFF::ls=$(ls -A | grep -v '^.git$' | paste -sd,)"
          echo "DIFF::src=$(cat src/*.c VERSION Makefile | sha256sum | cut -c1-8)"
          echo "DIFF::mode=$(stat -c %%a VERSION run.sh | paste -sd,)"
          echo "DIFF::same=$([ "$(cat build/ws.txt)" = "$PWD" ] && echo yes || echo no)"
          echo "DIFF::out=$(cat build/out.txt)"
      - run: sh tests/t${{ matrix.n }}.sh && echo "$PWD ${{ matrix.n }}" > r${{ matrix.n }}.txt
      - uses: actions/upload-artifact@v4
        with: {name: 'r-${{ matrix.n }}', path: 'r*.txt'}
  report:
    needs: [test, build]
    runs-on: ubuntu-latest
    timeout-minutes: 3
    steps:
%(rco)s      - uses: actions/download-artifact@v5
        with: {pattern: 'r-*', merge-multiple: true, path: in}
      - run: |
          echo "DIFF::r=$(ls in | paste -sd,)"
          echo "DIFF::paths=$(cut -d' ' -f1 in/* | sort -u | sed "s,^$PWD$,WS," | paste -sd,)"
          echo "DIFF::ls=$(ls -A | grep -v '^.git$' | paste -sd,)"
          [ '${{ needs.build.outputs.ws }}' = "$PWD" ] || [ -n "$MU_NOWS" ]
'''
BASE = {'Makefile': 'build/app: src/main.c src/lib.c VERSION\n\tmkdir -p build && $(CC) -DV=\\"$$(cat VERSION)\\" -o $@ src/main.c src/lib.c\n', 'VERSION': '1.0\n',
        'src/main.c': '#include <stdio.h>\nint twice(int);\nint main(void) { printf("%s %d\\n", V, twice(21)); return 0; }\n', 'src/lib.c': 'int twice(int n) { return 2 * n; }\n',
        'tests/t1.sh': 'grep -q " 42" build/out.txt\n', 'tests/t2.sh': 'grep -q "^$(cat VERSION) " build/out.txt\n', 'run.sh': '#!/bin/sh\necho hi\n', '.gitignore': 'build/\n*.log\n', 'docs/a.md': '# a\n'}
CO0 = "        with: {fetch-depth: 0}\n"
VAR = [('', '', '      - uses: actions/checkout@v5\n'), (CO0, '', ''), (CO0, CO0, '      - uses: actions/checkout@v5\n'), ('', CO0, '      - uses: actions/checkout@v5\n        with: {path: sub}\n'), ('', '        with: {sparse-checkout: "src\\ntests", sparse-checkout-cone-mode: true}\n', '')]


def yml(v):
    b, t, r = VAR[v]
    return YML % {'bco': b, 'tco': t, 'rco': r}


class S:
    def __init__(s, seed):
        s.r = random.Random(seed); s.d = '%s/uwork/q%d' % (MU, seed); s.seed = seed; s.v = 0; s.k = 0
        for p in (s.d, '%s/uhome/q%d' % (MU, seed), '%s/utmp/q%d' % (MU, seed)):
            if os.path.isdir(p):
                subprocess.run(['chmod', '-R', 'u+rwX', p]); shutil.rmtree(p)
            os.makedirs(p); os.chown(p, 61999, 61999)
        s.e = G.env('uhome/q%d' % seed, TMPDIR='%s/utmp/q%d' % (MU, seed))
        s.f = dict(BASE); s.f['.github/workflows/ci.yml'] = yml(0); s.cfg = ''
        s.put(); s.git('init', '-q', '-b', 'main'); s.git('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'); s.git('add', '-A'); s.git('commit', '-qm', 'one')

    def git(s, *a, ok=False):
        p = G.sh(['git', *a], s.d, s.e)
        if p.returncode and not ok:
            raise SystemExit(str(a) + p.stderr)
        return p.stdout.strip()

    def put(s):
        for p, c in s.f.items():
            f = os.path.join(s.d, p); os.makedirs(os.path.dirname(f), exist_ok=True)
            if not os.path.exists(f) or open(f).read() != c:
                open(f, 'w').write(c)
        for b, ds, fs in os.walk(s.d):
            if '.git' in ds and b == s.d: ds.remove('.git')
            for n in fs:
                p = os.path.join(b, n); rel = os.path.relpath(p, s.d)
                if rel not in s.f and rel != '.lci.yml': os.remove(p)
        subprocess.run(['chown', '-R', '61999:61999', s.d], check=True)

    def edit(s):
        s.k += 1; k = s.k; f = s.f
        o = s.r.choice(['lib', 'break', 'version', 'versiononly', 'test', 'docs', 'add', 'del', 'wf', 'revert', 'none', 'none', 'exec', 'swap'])
        if o == 'lib': f['src/lib.c'] = 'int twice(int n) { return n + n; } /* %d */\n' % k
        elif o == 'break': f['src/lib.c'] = 'int twice(int n) { return n * 3; } /* %d */\n' % k
        elif o == 'version': f['VERSION'] = '1.%d\n' % k
        elif o == 'versiononly': f['tests/t2.sh'] = 'grep -q "^1.%d " build/out.txt\n' % s.r.randint(0, 9)
        elif o == 'test': f['tests/t1.sh'] = 'grep -q " 42$" build/out.txt # %d\n' % k
        elif o == 'docs': f['docs/a.md'] = '# %d\n' % k
        elif o == 'add': f['extra/e%d.txt' % k] = 'e\n'
        elif o == 'del': [f.pop(p) for p in list(f) if p.startswith('extra/')]
        elif o == 'wf': s.v = s.r.randrange(len(VAR)); f['.github/workflows/ci.yml'] = yml(s.v)
        elif o == 'revert': f['src/lib.c'] = BASE['src/lib.c']; f['tests/t2.sh'] = BASE['tests/t2.sh']
        elif o == 'swap': f['swapd'] = 'x\n'; f.pop('swapd') if s.r.random() < .5 else None
        s.put()
        c = s.r.choice(['commit', 'commit', 'commit', 'amend', 'dirty'])
        if s.git('status', '--porcelain', ok=True):
            if c != 'dirty':
                s.git('add', '-A'); s.git('commit', '-q', '-m', o, *(['--amend'] if c == 'amend' else []))
        else: c = 'clean'
        return o + '/' + c

    def run(s, args, kill=None):
        if kill:
            p = subprocess.Popen(G.UID + [EXE, 'run', '--json'] + args, cwd=s.d, env=s.e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(kill[1])
            try: p.send_signal(kill[0])
            except ProcessLookupError: pass
            p.wait(60); time.sleep(.3)
            return None
        return res(G.sh([EXE, 'run', '--json'] + args, s.d, s.e))

    def control(s):
        c = s.d + 'c'
        for p in (c, '%s/uhome/qc' % MU, '%s/utmp/qc' % MU):
            if os.path.isdir(p):
                subprocess.run(['chmod', '-R', 'u+rwX', p]); shutil.rmtree(p)
        os.makedirs(MU + '/uhome/qc'); os.chown(MU + '/uhome/qc', 61999, 61999); os.makedirs(MU + '/utmp/qc'); os.chown(MU + '/utmp/qc', 61999, 61999)
        subprocess.run(['cp', '-a', s.d, c], check=True); shutil.rmtree(c + '/.git/lci', ignore_errors=True)
        if os.path.exists(c + '/.lci.yml'): os.remove(c + '/.lci.yml')
        return res(G.sh([EXE, 'run', '--json', '--no-cache', '--isolate'], c, G.env('uhome/qc', TMPDIR=MU + '/utmp/qc', LCI_SLOTS='0', MU_NOWS='1')))


def res(p):
    try:
        r = json.loads(p.stdout)['result']; full = json.load(open(os.path.join(r['log_dir'], 'result.json')))
    except Exception:
        return {'ERR': p.stdout[-300:] + p.stderr[-300:]}
    o = {'exit': p.returncode}
    for j in full['jobs']:
        for i, l in enumerate(j.get('legs') or [{'status': j['status'], 'reason': j.get('reason')}]):
            m = {}
            for st in l.get('steps') or []:
                lp = os.path.join(r['log_dir'], st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    for t in open(lp, errors='replace'):
                        if t.startswith('DIFF::'):
                            k, _, v = t[6:].rstrip('\n').partition('='); m[k] = v
                    if st.get('conclusion') == 'failure': m['_f'] = st.get('name')
            o['%s#%d' % (j['id'], i)] = (l['status'], l.get('reason') or '', m)
    return o


def diff(a, b):
    if 'ERR' in a or 'ERR' in b: return ['ERR %s | %s' % (a.get('ERR'), b.get('ERR'))]
    o = [] if (a['exit'] == 0) == (b['exit'] == 0) else ['exit %s/%s' % (a['exit'], b['exit'])]
    for k in sorted((set(a) | set(b)) - {'exit'}):
        x, y = a.get(k), b.get(k)
        if not x or not y: o.append('%s %s %s' % (k, x, y)); continue
        if x[0] != y[0]: o.append('%s %s want %s' % (k, x, y))
        elif 'cached' not in x[1]:
            p, q = dict(x[2]), dict(y[2]); p.pop('same', 0) if q.get('same') == 'no' else 0; q.pop('same', 0) if q.get('same') == 'no' else 0
            for z in (p, q):
                if z is q and 'paths' in z: z['paths'] = 'WS'
            if p != q: o.append('%s %s want %s' % (k, p, q))
    return o


CFG = ['', 'isolate: true\n', 'reuse: [duplicate-legs]\n', 'reuse: [npm-ci, duplicate-legs]\nparallel: 3\n', 'parallel: 4\n', 'task_cache:\n  - {job: ci.yml/lint, inputs: ["**"]}\n  - {job: ci.yml/test, inputs: ["**"]}\n']
if __name__ == '__main__':
    for seed in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        s = S(seed); cfg = s.r.choice(CFG); s.f['.gitignore'] = 'build/\n*.log\n.lci.yml\n'; s.put(); s.git('commit', '-qam', 'ig')
        open(s.d + '/.lci.yml', 'w').write(cfg or 'isolate: false\n'); os.chown(s.d + '/.lci.yml', 61999, 61999)
        n = s.r.randint(5, 8); hist = []; bad = 0
        for i in range(n):
            ed = s.edit() if i else 'start'
            pre = s.r.choice([None, None, None, 'int', 'kill', 'job', 'shared', 'nocache', 'failed'])
            if pre in ('int', 'kill'):
                s.run(['--isolate', '--no-cache'], (signal.SIGINT if pre == 'int' else signal.SIGKILL, s.r.uniform(.05, 1.6)))
            elif pre == 'job': s.run(['--isolate', '--job', s.r.choice(['build', 'test', 'report', 'lint'])])
            elif pre == 'shared': s.run(['--isolate=false'])
            elif pre == 'nocache': s.run(['--isolate', '--no-cache'])
            elif pre == 'failed': s.run(['--isolate', '--failed'])
            if pre == 'shared': G.sh(['git', 'checkout', '-q', '--', '.'], s.d, s.e) if not ed.endswith('dirty') else 0; s.put()
            a = s.run(['--isolate']); hist.append((ed, pre))
            b = s.control()
            q = diff(a, b)
            if q and s.run(['--isolate', '--no-cache']) is not None:
                bad += 1
                print('seed', seed, 'cfg', cfg.replace('\n', ' '), 'step', i, 'wf', s.v, hist)
                for x in q: print('     ', x[:600])
        print('seed', seed, 'runs', n, 'bad', bad, flush=True)
