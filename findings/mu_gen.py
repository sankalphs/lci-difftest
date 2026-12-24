#!/usr/bin/env python3
"""MU generator: pipelines of 3 to 8 jobs with artifacts; what does a job see of an earlier job?

mu_gen.py write <seed> <dir>          writes the repository of a seed (one commit is made by the caller)
mu_gen.py fuzz <first> <last> [lci]   each seed: lci run --isolate with slots, compared with LCI_SLOTS=0 (control) and with the probe rules
mu_gen.py show <seed>                 the workflow

Each job probes before its checkout, after it and after its downloads. Run it in a private mount namespace, lci runs as uid 61999:
  unshare -m --propagation private sh -c 'mount --bind <own folder> /mnt && MU_ROOT=/mnt python3 findings/mu_gen.py fuzz 1 9'
"""
import json, os, random, re, shutil, subprocess, sys, textwrap
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
MU = os.environ.get('MU_ROOT', 'mu-work')
U = '-c user.name=x -c user.email=x@example.invalid'
BASE = {'a.txt': 'one\n', 'b.txt': 'two\n', 'sub/c.txt': 'three\n', 'sub/deep/d.txt': 'four\n', 'run.sh': '#!/bin/sh\necho hi\n',
        '.gitignore': 'build/\n*.log\ndist/\n', '.gitattributes': '*.sh text eol=lf\n', 'crlf.txt': 'x\r\ny\r\n', 'docs/index.md': '# d\n', 'pkg/m.py': 'X = 1\n'}
# probe: pre = before the checkout, post = after it, dl = after the downloads
PROBE = r'''
#!/bin/bash
# probe.sh <name>: prints P|<name>|<line> and one DIFF:: hash per section
n=$1; cd "$GITHUB_WORKSPACE" || { echo "DIFF::${n}_nows=1"; exit 0; }
sec() { local k=$1; local t; t=$(cat); printf '%s\n' "$t" | sed "s/^/P|$n|$k|/"; echo "DIFF::${n}_$k=$(printf '%s' "$t" | sha256sum | cut -c1-10)"; }
find . -name .git -prune -o -printf '%P|%y|%m|%l|%n\n' 2>&1 | LC_ALL=C sort | sed 's/|\(d\)|\([0-9]*\)|\(.*\)|[0-9]*$/|\1|\2|\3|/' | sec tree
find . -name .git -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0r sha256sum | sec hash
ls -A "$GITHUB_WORKSPACE/.." | sed "s/^$(basename "$GITHUB_WORKSPACE")\$/WS/" | sec parent
ls -A "$RUNNER_TEMP" | grep -v '^_\|^git-credentials-\|\.sh$' | sec temp
[ -L "$GITHUB_WORKSPACE" ] && echo link | sec wslink
if [ -e .git ]; then
  { git status --porcelain --ignored 2>&1; git symbolic-ref -q HEAD || echo detached; git stash list; git worktree list | wc -l; } | sec status
  git for-each-ref --format='%(refname) %(objecttype)' | grep -v '^refs/remotes/origin/' | sec refs
  git config --local --list | grep -v 'extraheader\|includeif\|^remote.origin.url' | LC_ALL=C sort | sec config
  { git ls-files -v; git ls-files -s | awk '{print $1,$3,$4}'; } | sec index
  { ls .git/hooks | grep -v '\.sample$'; ls -A .git | grep -v '^lci-slot$\|^logs$\|^FETCH_HEAD$\|^packed-refs$\|^ORIG_HEAD$\|^branches$\|^COMMIT_EDITMSG$'; cat .git/info/exclude | grep -v '^#'; } | sec gitdir
  { git rev-list --count HEAD; git log -1 --format=%s; } | sec head
  find . -name .git -prune -o -newermt '2027-06-01' -print | sec future
fi
true
'''
# what a job does with its workspace after its work; each is one line of bash, relative to the workspace
MUT = {
    'none': 'true', 'edit': 'echo x >> a.txt; echo y > sub/new.txt', 'delete': 'rm -rf sub b.txt', 'untracked': 'mkdir -p build/o tmp1/e; echo o > build/o/x; echo l > x.log',
    'modes': 'chmod 600 a.txt; chmod +x b.txt; chmod -x run.sh; chmod 700 sub', 'umask': 'umask 077; mkdir -p gen/d; echo g > gen/d/f; echo z > a.txt',
    'swap': 'rm -rf sub; echo f > sub; rm a.txt; mkdir a.txt; echo 1 > a.txt/z', 'links': 'ln -s ../nothing dangling; ln -sfn b.txt a.txt; ln b.txt hard.txt',
    'commit': f'echo m >> a.txt; git {U} commit -qam c; git tag t1; git branch side; echo s >> b.txt; git {U} stash -q',
    'orphan': f'git checkout -q --orphan gh; git rm -rfq .; echo i > index.html; git add index.html; git {U} commit -qm gh',
    'config': 'git config alias.x status; git config core.fileMode false; git config core.excludesFile /dev/null; git remote add up https://example.invalid/x; chmod +x a.txt',
    'hooks': 'printf "#!/bin/sh\\ntouch HOOKED\\n" > .git/hooks/post-checkout; chmod +x .git/hooks/post-checkout; echo zz >> .git/info/exclude',
    'worktree': 'git worktree add -q ../wt HEAD', 'staged': 'echo n > new.txt; git add new.txt; git rm -q --cached b.txt; git add -N .',
    'assume': 'git update-index --assume-unchanged a.txt; echo q > a.txt', 'skipwt': 'git update-index --skip-worktree b.txt; echo q > b.txt',
    'rmgit': 'rm -rf .git', 'reinit': 'rm -rf .git; git init -q; git add -A', 'rmall': 'find . -mindepth 1 -delete', 'gitfile': 'mv .git ../g; echo "gitdir: ../g" > .git',
    'parent': 'mkdir -p ../out/ro; echo p > ../out/p; echo r > ../out/ro/f; chmod 555 ../out/ro; echo t > "$RUNNER_TEMP/keep.txt"',
    'odd': 'touch " lead" "trail " "$(printf \'n\\nl\')" "$(printf \'\\377\')" -- -dash "a*b" "q\\"t"',
    'gone': 'cd ..; rm -rf "$GITHUB_WORKSPACE"', 'movedlink': 'cd ..; mv "$GITHUB_WORKSPACE" moved; ln -s "$PWD/moved" "$GITHUB_WORKSPACE"',
    'wsfile': 'cd ..; rm -rf "$GITHUB_WORKSPACE"; echo f > "$GITHUB_WORKSPACE"', 'wsro': 'mkdir -p build/x; touch build/x/y; chmod 555 build/x build .',
    'merge': f'git checkout -q -b m1; echo 1 > a.txt; git {U} commit -qam 1; git checkout -q -b m2 HEAD~0; git {U} commit -q --allow-empty -m e; echo 2 > a.txt; git add a.txt',
    'gc': 'git gc -q; git pack-refs --all', 'badindex': 'echo x > .git/index', 'lock': 'touch .git/index.lock .git/HEAD.lock .git/config.lock .git/shallow.lock',
    'sparse': 'git sparse-checkout init --cone; git sparse-checkout set sub', 'cache': 'mkdir -p node_modules/q .venv/bin; echo q > node_modules/q/i.js; echo v > .venv/bin/v; cp -r node_modules pkg/',
}
CO = [None, {}, {}, {}, {'fetch-depth': 0}, {'fetch-depth': 0}, {'fetch-depth': 2}, {'fetch-tags': 'true'}, {'path': 'co'}, {'sparse-checkout': 'sub'}, {'clean': 'false'}, {'persist-credentials': 'false'}, {'lfs': 'true'}, {'ref': '${{ github.sha }}'}]


# rarer states of a clone; only the chain mode uses them (MU_CHAIN=2)
MUT2 = {
    'none': 'true', 'samesize': "sed 's/./Z/' a.txt > z; touch -r a.txt z; cat z > a.txt; touch -r z a.txt; rm z", 'swapsame': 'cp -p a.txt z; tr a-y b-z < z > a.txt; touch -r z a.txt; rm z',
    'future': 'touch -d 2038-01-01 a.txt b.txt sub', 'past': 'find . -name .git -prune -o -type f -exec touch -d @0 {} +',
    'replace': f'N=$(echo evil | git hash-object -w --stdin); git replace $(git rev-parse HEAD:a.txt) $N; git {U} notes add -m x HEAD',
    'grafts': 'git rev-parse HEAD > .git/info/grafts', 'alternates': 'git init -q ../alt; echo "$PWD/../alt/.git/objects" > .git/objects/info/alternates',
    'splitindex': 'git update-index --split-index', 'untrcache': 'git config core.untrackedCache true; git update-index --force-untracked-cache; mkdir -p uu; echo 1 > uu/1; git status >/dev/null',
    'fsmon': 'printf "#!/bin/sh\\nprintf \'tok\\\\0\'\\n" > .git/hooks/fsm; chmod +x .git/hooks/fsm; git config core.fsmonitor .git/hooks/fsm; git update-index --fsmonitor; git status >/dev/null; echo hid > a.txt',
    'filter': 'git config remote.origin.promisor true; git config remote.origin.partialclonefilter blob:none',
    'attr': 'printf "*.txt text eol=crlf\\n" > .git/info/attributes; rm a.txt; git checkout a.txt', 'attrfile': 'printf "*.txt text eol=crlf\\n" > .gitattributes; git add --renormalize .; rm b.txt; git checkout b.txt',
    'smudge': "git config filter.up.smudge 'tr a-z A-Z'; git config filter.up.clean 'tr A-Z a-z'; echo '*.txt filter=up' > .git/info/attributes; rm a.txt b.txt; git checkout a.txt b.txt",
    'emptyobj': 'f=.git/objects/$(git rev-parse HEAD:a.txt | sed "s,^..,&/,"); [ -f $f ] && { chmod +w $f; : > $f; }; git repack -q 2>/dev/null',
    'rmobj': 'find .git/objects -type f -delete', 'halfobj': 'find .git/objects -name "*.idx" -delete', 'commitgraph': 'git commit-graph write --reachable; git multi-pack-index write',
    'rebase': f'git {U} commit -q --allow-empty -m a1; GIT_SEQUENCE_EDITOR="sed -i s/^pick/edit/" git {U} rebase -q -i HEAD~1', 'bisect': 'git bisect start; git bisect bad',
    'worktreecfg': 'git config extensions.worktreeConfig true; git config --worktree core.bare true', 'corews': 'git config core.worktree /nonexistent', 'bare': 'git config core.bare true',
    'headbranch': 'git symbolic-ref HEAD refs/heads/nothing', 'headbad': 'echo garbage > .git/HEAD', 'cfgbad': 'echo "[broken" >> .git/config', 'refbad': 'mkdir -p .git/refs/heads/x; echo zz > .git/refs/heads/x/y',
    'emptydirs': 'mkdir -p e1/e2/e3 sub/e4', 'gitignored': 'echo "*" > .gitignore; echo s > secret.txt; mkdir -p ig; echo 1 > ig/.gitignore; echo 2 > ig/f',
    'nested': 'mkdir -p vend; git init -q vend/lib; echo v > vend/lib/v', 'gitro': 'chmod -R a-w .git', 'noperm': 'chmod 000 a.txt sub', 'gitlink': 'ln -s "$PWD/.git" dotgit; ln -s "$PWD" self',
    'mvgit': 'mv .git ../dg; ln -s ../dg .git', 'bigname': 'mkdir -p $(printf "d%.0s" $(seq 200))/$(printf "e%.0s" $(seq 200)); touch $(printf "f%.0s" $(seq 250))',
}


def ind(s, n):
    return textwrap.indent(s.strip('\n'), ' ' * n) + '\n'


def chain(seed):
    """One job per change of MUT, in a shuffled order, all with the same checkout: each job probes what the one before left."""
    r = random.Random(seed); MUT = globals()['MUT2' if os.environ['MU_CHAIN'] == '2' else 'MUT']; k = [m for m in MUT if m not in ['none'] + os.environ.get('MU_SKIP', '').split()]; r.shuffle(k)
    co = json.loads(os.environ.get('MU_CO', 'null')) or [{}, {'fetch-depth': 0}, {'fetch-depth': 2}, {'fetch-tags': 'true'}][seed % 4]
    s = ''
    for i, m in enumerate(k + ['none']):
        s += '  j%d:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    if: always()\n' % i + ('    needs: j%d\n' % (i - 1) if i else '')
        s += '    steps:\n      - name: boot\n        shell: bash {0}\n        run: |\n' + ind(BOOT, 10) + '      - uses: actions/checkout@v5\n' + ('        with: %s\n' % json.dumps(co) if co else '')
        s += '      - name: probe after %s\n        shell: bash {0}\n        run: bash "$RUNNER_TEMP/_mu/probe.sh" post\n' % (k[i - 1] if i else 'nothing')
        s += '      - uses: actions/%s\n        with: {name: "x%d", path: docs}\n' % ('upload-artifact@v4', i)
        s += '      - name: mutate\n        shell: bash {0}\n        run: |\n' + ind(('(%s)' if m in ('gone', 'movedlink', 'wsfile') else '%s') % MUT[m], 10) + '          exit 0\n'
    s += '  last:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    needs: j%d\n    steps:\n      - uses: actions/download-artifact@v5\n        with: {pattern: "x*", path: in}\n      - run: ls in | wc -l\n' % len(k)
    return 'name: mu-chain%d\non: push\npermissions: {contents: read}\njobs:\n' % seed + s, [{'co': co, 'mut': [m]} for m in k + ['none']]


def gen(seed):
    if os.environ.get('MU_CHAIN'):
        return chain(seed)
    r = random.Random(seed)
    n = r.randint(3, 8)
    jobs, meta = [], []
    for i in range(n):
        deps = sorted(r.sample(range(i), r.randint(1, min(i, 3)))) if i and r.random() < .85 else ([i - 1] if i else [])  # a chain: the order is fixed
        co = r.choice(CO)
        if i and i - 1 not in deps:
            deps.append(i - 1)
        mx = r.random() < .2
        mut = [r.choice(list(MUT)) for _ in range(r.randint(1, 2))]
        if co is None or co.get('path'):
            mut = [m for m in mut if m in ('none', 'untracked', 'umask', 'parent', 'odd', 'gone', 'movedlink', 'wsfile', 'reinit', 'cache', 'rmall')] or ['untracked']
        plain = r.random() < .15 and i  # not an artifact job: its own slot
        two = co is not None and not co.get('path') and r.random() < .15
        s = '  j%d:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    if: always()\n' % i
        if deps:
            s += '    needs: [%s]\n' % ', '.join('j%d' % d for d in deps)
        if mx:
            s += '    strategy: {fail-fast: false, max-parallel: 1, matrix: {m: [1, 2]}}\n'
        leg = '-${{ matrix.m }}' if mx else ''
        s += '    env: {LEG: "j%d%s"}\n    steps:\n' % (i, leg)
        s += '      - name: probe pre\n        shell: bash {0}\n        run: |\n' + ind(BOOT, 10) + '          bash "$RUNNER_TEMP/_mu/probe.sh" pre\n'
        dls = []
        for d in deps:
            if meta[d]['plain'] or plain:
                continue
            k = r.random()
            w = {'pattern': 'art-j%d*' % d, 'path': 'in/j%d' % d} if k < .5 else {'pattern': 'art-j%d*' % d, 'path': 'in/j%d' % d, 'merge-multiple': 'true'}
            dls.append('      - uses: actions/download-artifact@v5\n        with: %s\n' % json.dumps(w))
        first = dls and r.random() < .1
        if first:
            s += dls.pop()
        if co is not None:
            s += '      - uses: actions/checkout@v5\n' + ('        with: %s\n' % json.dumps(co) if co else '')
        s += '      - name: probe post\n        shell: bash {0}\n        run: bash "$RUNNER_TEMP/_mu/probe.sh" post\n'
        s += ''.join(dls)
        s += '      - name: probe dl\n        shell: bash {0}\n        run: bash "$RUNNER_TEMP/_mu/probe.sh" dl\n'
        s += '      - name: work\n        shell: bash {0}\n        run: |\n          mkdir -p dist; echo "$LEG $GITHUB_WORKSPACE/dist" | sed "s,$GITHUB_WORKSPACE,WS," > dist/$LEG.txt; cp a.txt dist/a-$LEG.txt 2>/dev/null; true\n'
        if not plain:
            s += '      - uses: actions/upload-artifact@v4\n        with: {name: "art-j%d%s", path: dist}\n' % (i, leg)
        s += '      - name: mutate\n        shell: bash {0}\n        run: |\n' + ''.join(ind(MUT[m], 10) if m not in ('gone', 'movedlink', 'wsfile') else ind('(' + MUT[m] + ')', 10) for m in mut) + '          exit 0\n'
        if two and not set(mut) & {'gone', 'movedlink', 'wsfile', 'badindex'}:
            s += '      - uses: actions/checkout@v5\n      - name: probe two\n        shell: bash {0}\n        run: bash "$RUNNER_TEMP/_mu/probe.sh" two\n'
        meta.append({'plain': bool(plain), 'mut': mut, 'co': co, 'mx': mx})
        jobs.append(s)
    return 'name: mu%s\non: push\npermissions: {contents: read}\njobs:\n' % seed + ''.join(jobs), meta


BOOT = 'mkdir -p "$RUNNER_TEMP/_mu"\ncat > "$RUNNER_TEMP/_mu/probe.sh" <<\'MU_EOF\'\n' + PROBE.strip('\n') + '\nMU_EOF'


def write(seed, d):
    y, meta = gen(seed)
    for p, c in dict(BASE, **{'.github/workflows/ci.yml': y}).items():
        f = os.path.join(d, p); os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w', newline='').write(c)
    os.chmod(os.path.join(d, 'run.sh'), 0o755)
    return meta


# ---- local runs, as a user that is not root
def env(home='uhome', **kw):
    import linux_host as L
    e = {k: v for k, v in os.environ.items() if not L.SCRUB.search(k)}
    e.update(HOME=MU + '/' + home, TMPDIR=MU + '/utmp', GIT_CONFIG_GLOBAL=MU + '/gitconfig', LCI_DOCKER='0', XDG_RUNTIME_DIR=MU + '/utmp')
    e.update(kw)
    return e


UID = ['setpriv', '--reuid=61999', '--regid=61999', '--clear-groups', '--bounding-set=-all', '--']


def sh(cmd, cwd, e, timeout=170):
    return subprocess.run(UID + cmd, cwd=cwd, env=e, capture_output=True, text=True, errors='replace', timeout=timeout)


def repo(seed):
    d = os.path.join(MU, 'uwork', 's%s' % seed)
    e = env()
    if os.path.isdir(d):
        sh(['chmod', '-R', 'u+rwX', d], MU, e); shutil.rmtree(d)
    os.makedirs(d); meta = write(seed, d)
    subprocess.run(['chown', '-R', '61999:61999', d], check=True)
    for i, c in enumerate((['git', 'init', '-q', '-b', 'main'], ['git', 'remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'], ['git', 'add', '-A'], ['git', 'commit', '-qm', 'one'],
              ['git', 'tag', 'v1'], ['git', 'branch', 'other'], ['git', 'commit', '-q', '--allow-empty', '-m', 'two'], ['git', 'commit', '-q', '--allow-empty', '-m', 'three'])):
        p = sh(c, d, e)
        if p.returncode:
            raise SystemExit(p.stderr)
    k = os.environ.get('MU_SRC')  # worktree: a linked worktree is the source; shallow: a shallow clone
    if k:
        w = d + k
        if os.path.isdir(w):
            sh(['chmod', '-R', 'u+rwX', w], MU, e); shutil.rmtree(w)
        p = sh(['git', 'worktree', 'add', '-q', '-b', 'feat', w], d, e) if k == 'worktree' else sh(['git', 'clone', '-q', '--depth', '1', 'file://' + d, w], MU, e)
        if p.returncode:
            raise SystemExit(p.stderr)
        if k == 'shallow':
            sh(['git', 'remote', 'set-url', 'origin', 'https://github.com/sankalphs/lci-difftest.git'], w, e)
        d = w
    return d, meta


def lci(d, args, e, exe=MU + '/bin/lci', timeout=170):
    p = sh([exe, 'run', '--json', '--no-cache'] + args, d, e, timeout)
    try:
        r = json.loads(p.stdout)['result']; full = json.load(open(os.path.join(r['log_dir'], 'result.json')))
    except Exception:
        return {'ERR': p.stdout[-600:] + p.stderr[-600:]}
    out = {}
    for j in full['jobs']:
        for l in j.get('legs') or []:
            o = out[l.get('name', j['id'])] = {'status': l['status'], 'steps': [], 'sec': {}}
            for st in l.get('steps') or []:
                c = st.get('conclusion') or st.get('status')
                lp = os.path.join(r['log_dir'], st.get('log') or '')
                t = open(lp, errors='replace').read() if st.get('log') and os.path.isfile(lp) else ''
                if c != 'success':
                    o['steps'].append((st.get('name'), c, t[-300:]))
                for line in t.splitlines():
                    if line.startswith('P|'):
                        _, n, k, v = line.split('|', 3); o['sec'].setdefault(n + '_' + k, []).append(v)
    return out


def cmp(a, b):
    o = []
    if 'ERR' in a or 'ERR' in b:
        return [str(a.get('ERR')), str(b.get('ERR'))]
    for j in sorted(set(a) | set(b)):
        x, y = a.get(j), b.get(j)
        if not x or not y:
            o.append('%s only in one run' % j); continue
        if x['status'] != y['status'] or [s[:2] for s in x['steps']] != [s[:2] for s in y['steps']]:
            o.append('%s status %s/%s %s %s' % (j, x['status'], y['status'], x['steps'], y['steps']))
        for k in sorted(set(x['sec']) | set(y['sec'])):
            p, q = x['sec'].get(k), y['sec'].get(k)
            p, q = [[re.sub(r'(WIP on \S+: |On \S+: )\w+', r'\1', l) for l in z or []] for z in (p, q)]
            if p != q:
                o.append('%s %s  only slots: %s  only control: %s' % (j, k, [l for l in p if l not in q][:6], [l for l in q if l not in p][:6]))
    return o


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'show':
        print(gen(int(sys.argv[2]))[0])
    elif cmd == 'write':
        print(write(int(sys.argv[2]), sys.argv[3]))
    else:
        exe = sys.argv[4] if len(sys.argv) > 4 else MU + '/bin/lci'
        for s in range(int(sys.argv[2]), int(sys.argv[3]) + 1):
            d, meta = repo(s)
            a = lci(d, ['--isolate'], env(), exe)
            b = lci(d, ['--isolate'], env('uhome0', LCI_SLOTS='0'), exe)
            o = cmp(a, b)
            print('seed', s, 'jobs', len(meta), 'legs', len(a), 'DIFFS' if o else 'same', [(i, m['co'], m['mut']) for i, m in enumerate(meta)] if o else '', flush=True)
            for x in o:
                print('    ', x)
