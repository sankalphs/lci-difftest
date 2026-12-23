#!/usr/bin/env python3
"""State that a reused slot keeps: pv_tool.py [probe...]   (no args: every probe); pv_tool.py fuzz <seed> [n]

Each probe leaves state behind in run 1 (commit A). Run 2 (commit B) dumps the visible state right after the checkout. The dump
of a run with slots is compared with that of LCI_SLOTS=0. Env: DT_HOME, DIFFTEST_WORK (see BRIEF.md), LCI, PV_DEPTH, PV_KEEP.
"""
import json, os, random, re, time, shutil, subprocess, sys, difflib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import linux_host as L  # noqa: E402

STATE = r'''
exec >"$PV_OUT" 2>&1
echo "== tree"; find . -path ./.git -prune -o -printf '%P|%y|%m|%s|%l|%u|%n\n' | sort
echo "== hash"; find . -path ./.git -prune -o -type f -print0 | sort -z | xargs -0r sha256sum
echo "== status"; git status --porcelain --ignored
echo "== refs"; git for-each-ref; git symbolic-ref HEAD
echo "== config"; git config --list --show-scope | grep -v '^system'
echo "== gitdir"; ls -A .git; ls -A .git/info .git/hooks .git/objects/info; cat .git/shallow; cat .git/description
echo "== reflog"; git reflog; echo "== stash"; git stash list; git worktree list | wc -l
echo "== index"; git ls-files -v; git ls-files -s | awk '{print $1,$3,$4}'
echo "== fsck"; git fsck --no-dangling; echo "rc=$?"
echo "== hidden"; git cat-file --batch-all-objects --batch-check | awk '{print $2}' | sort | uniq -c
echo "== acl"; getfacl -R --skip-base . 2>/dev/null | head -20
echo "== temp"; ls -A "$RUNNER_TEMP"; ls -ld "$RUNNER_TEMP" | cut -c1-10; echo "== rws"; ls -A "$GITHUB_WORKSPACE/.."
echo "== umask"; umask
'''
BASE = {'a.txt': 'one\n', 'b.txt': 'two\n', 'sub/c.txt': 'three\n', 'sub/deep/d.txt': 'four\n', 'run.sh': '#!/bin/sh\necho hi\n',
        '.gitignore': 'build/\n*.log\n', '.gitattributes': '*.sec filter=pv\n*.sh text eol=lf\n', 'k.sec': 'cipher\n', 'crlf.txt': 'x\r\ny\r\n'}
U = '-c user.name=x -c user.email=x@example.invalid'
DIRT = {
    'fifo_root': 'mkfifo pipe', 'fifo_tracked_dir': 'mkfifo sub/pipe', 'fifo_ignored': 'mkdir -p build; mkfifo build/p; mkfifo x.log',
    'socket': 'python3 -c "import socket;s=socket.socket(socket.AF_UNIX);s.bind(\'app.sock\')"',
    'untracked_fifo_dir': 'mkdir run; mkfifo run/p; touch run/f',
    'filemode': 'chmod +x a.txt run.sh; git config core.fileMode false; git status',
    'filemode_nostatus': 'chmod -R 777 .; git config core.fileMode false',
    'filter_local': 'git config filter.pv.smudge "tr a-z A-Z"; git config filter.pv.clean "tr A-Z a-z"; rm k.sec; git checkout k.sec; cat k.sec; git status --porcelain',
    'filter_add': 'git config filter.pv.clean "tr A-Z a-z"; echo CIPHER > k.sec; git add k.sec; git status --porcelain',
    'info_attr': 'echo "*.txt text eol=crlf" > .git/info/attributes; rm a.txt; git checkout a.txt; file a.txt',
    'autocrlf': 'git config core.autocrlf true; rm a.txt sub/c.txt; git checkout a.txt sub/c.txt',
    'split_index': 'git update-index --split-index', 'untracked_cache': 'git update-index --untracked-cache; git status; echo z>zz; git status',
    'manyfiles': 'git config feature.manyFiles true; echo q>>a.txt; git add a.txt; git status',
    'sparse_index': 'git sparse-checkout init --cone --sparse-index; git sparse-checkout set sub; git sparse-checkout disable',
    'intent': 'echo n > new.txt; git add -N new.txt', 'staged': 'echo n > new.txt; mkdir n2; echo b > n2/x; git add .',
    'ita_ignored': 'echo n > n.log; git add -f n.log; mkdir -p build; echo o > build/o; git add -f build/o; echo p> build/p',
    'trustctime': 'git config core.trustctime false; touch -r a.txt ../pv-ref; printf "ONE\\n" > a.txt; touch -r ../pv-ref a.txt; rm ../pv-ref; git status --porcelain',
    'orphan': f'git checkout -q --orphan gh; git rm -rfq .; echo i > index.html; git add index.html; git {U} commit -qm gh; echo l > left.txt',
    'orphan_unborn': 'git checkout -q --orphan gh; git rm -rfq .; echo i > index.html',
    'commit': f'echo more >> a.txt; git {U} commit -qam c; git tag t1; git {U} notes add -m n; git {U} stash; git replace HEAD HEAD~1',
    'gc': 'git gc -q; git repack -adq; git pack-refs --all; git update-server-info; ls .git/objects/info', 'commit_graph': 'git commit-graph write --reachable; ls .git/objects/info; git multi-pack-index write',
    'worktree': f'git worktree add -q wt HEAD; git worktree add -q ../wt2 HEAD', 'worktree_rm': 'git worktree add -q sub/wt HEAD; rm -rf .git/worktrees',
    'chown': 'chown -R 1000:1000 a.txt sub', 'chown_all': 'chown -R 1000:1000 .', 'acl': 'setfacl -R -m u:1000:rwx . && setfacl -d -m u:1000:rwx sub',
    'symlink_dir': 'mkdir -p ../pv-out; echo o > ../pv-out/c.txt; rm -rf sub; ln -s ../pv-out sub',
    'dir_file': 'rm a.txt; mkdir a.txt; echo 1 > a.txt/z; rm -rf sub; echo f > sub', 'hardlink': 'ln a.txt ../../pv-hl ; ln b.txt b2.txt',
    'locks': 'touch .git/index.lock .git/HEAD.lock .git/shallow.lock .git/config.lock .git/refs/heads/x.lock',
    'hooks': 'printf "#!/bin/sh\\ntouch HOOKED\\n" > .git/hooks/post-checkout; chmod +x .git/hooks/post-checkout; mkdir h; cp .git/hooks/post-checkout h/; git config core.hooksPath h',
    'global': 'git config --local alias.x status; git config --worktree a.b c; git remote add up https://example.invalid/x',
    'reset_soft': 'git fetch -q --deepen=1 || true; git reset -q --soft HEAD~1 || true', 'readonly': 'chmod -R a-w . ; chmod 555 .',
    'unmerged': 'printf "100644 $(git hash-object -w a.txt) 1\\ta.txt\\n100644 $(git hash-object -w b.txt) 2\\ta.txt\\n0 0000000000000000000000000000000000000000 0\\tb.txt\\n" | git update-index --index-info; echo u > a.txt',
    'nested_gitlink_files': 'mkdir dep; (cd dep; git init -q; echo d > d; git add .; git %s commit -qm d); git add dep 2>/dev/null; rm -rf dep/.git' % U,
    'desc': 'echo hello > .git/description', 'fsmonitor': 'printf "#!/bin/sh\\nprintf t0; printf \\"\\\\0\\"\\n" > .git/fsm; chmod +x .git/fsm; git config core.fsmonitor .git/fsm; git config core.fsmonitorHookVersion 2; git status >/dev/null; git update-index --fsmonitor; git status > /dev/null; echo changed > a.txt',
    'worktreecfg': 'git config core.worktree ..; true', 'bare': 'git config core.bare true', 'alt': 'echo /nonexistent/objects >> .git/objects/info/alternates',
    'symlinks_off': 'git config core.symlinks false; ln -sf b.txt a.txt', 'xattr': 'setfattr -n user.x -v 1 a.txt', 'rm_git': 'rm -rf .git', 'gitfile': 'mv .git ../g; echo "gitdir: ../g" > .git',
    'rm_objects': 'rm -rf .git/objects/pack', 'rm_index': 'rm .git/index', 'corrupt_index': 'echo x > .git/index', 'rm_ws': 'rm -rf ./* ', 'immut_dir': 'mkdir -p build/x/y; touch build/x/y/z; chmod 0 build/x/y build/x build',
    'oddnames': 'touch " lead" "trail " $\'new\\nline\' \'quo"te\' $\'\\xff\\xfe\' -- -dash .git2; mkdir .GIT; touch .GIT/x sub/.gitx',
}


def yml(dirt, depth):
    w = 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n        with: {fetch-depth: %s}\n      - shell: bash {0}\n        run: |\n' % depth
    ind = lambda s: ''.join('          ' + l + '\n' for l in s.strip('\n').split('\n'))
    return w + ind(STATE) + '      - shell: bash {0}\n        run: |\n' + ind(GUARD + '\n' + dirt + '\ntrue')


# Each step that leaves state behind first checks every link of the workspace: a target outside runner.workspace stops the run.
GUARD = '''W=$(realpath "$GITHUB_WORKSPACE/..")
find . -path ./.git -prune -o -type l -print0 | while IFS= read -r -d '' l; do
  case "$(realpath -m -- "$l")/" in "$W"/*) ;; *) echo "PV_GUARD $l"; exit 97;; esac
done || { echo "PV_GUARD stop"; exit 97; }'''


def inside(root, p):
    root, t = os.path.realpath(root), os.path.realpath(p)
    if t != root and not t.startswith(root + os.sep):
        raise SystemExit('PV_GUARD: %s resolves to %s, outside of the test folder' % (p, t))
    return p


ENV = None


def init_env():
    global ENV
    for i in range(20):  # another process may hold .gitconfig.lock
        try:
            ENV = L.clean_env(); return ENV
        except subprocess.CalledProcessError:
            time.sleep(.1 * i)


class Repo:
    def __init__(s, name):
        s.env = dict(ENV or init_env())
        s.d = os.path.join(s.env['DIFFTEST_WORK'], name)
        shutil.rmtree(s.d, ignore_errors=True); os.makedirs(s.d)
        s.g('init', '-q', '-b', 'main'); s.g('remote', 'add', 'origin', 'https://github.com/sankalphs/lci-difftest.git'); s.i = 0

    def g(s, *a):
        return subprocess.run(['git', '-C', s.d, *a], check=True, env=s.env, capture_output=True, text=True, errors='replace').stdout.strip()

    def write(s, files):
        for p, c in files.items():
            f = inside(s.d, os.path.join(s.d, p))
            if c is None:
                os.remove(f); continue
            os.makedirs(os.path.dirname(f), exist_ok=True)
            open(f, 'wb').write(c if isinstance(c, bytes) else c.encode())

    def commit(s, files, msg=None):
        s.write(files); s.i += 1; s.g('add', '-A'); s.g('commit', '-q', '--allow-empty', '-m', msg or 'c%d' % s.i)

    def run(s, slots=True, args=(), env=None, timeout=120):
        out = os.path.join(s.d + '.out'); open(out, 'w').close()
        e = dict(s.env, PV_OUT=out, **(env or {}))
        if not slots:
            e.update(LCI_SLOTS='0', HOME=s.env['HOME'] + '0')
        p = subprocess.run([os.environ.get('LCI', 'lci'), 'run', '--json', '--no-cache', '--isolate', *args], cwd=s.d, env=e, capture_output=True, text=True, timeout=timeout)
        return p, open(out, errors='replace').read()


def steps(p):
    try:
        r = json.loads(p.stdout)['result']
        full = json.load(open(os.path.join(r['log_dir'], 'result.json')))
    except Exception:
        return 'bad json ' + p.stdout[-300:] + p.stderr[-300:]
    o = []
    for j in full.get('jobs', []):
        for l in j.get('legs') or []:
            for st in l.get('steps') or []:
                if (st.get('conclusion') or st.get('status')) != 'success':
                    lp = os.path.join(r['log_dir'], st.get('log') or '')
                    o.append('%s %s %s\n%s' % (j['id'], st.get('name', '')[:60], st.get('conclusion') or st.get('status'), open(lp, errors='replace').read()[-900:] if os.path.isfile(lp) else st))
    return '\n'.join(o)


NOISE = re.compile(r'^(branches|lci-slot|rc=\d|error: HEAD: invalid reflog.*|[0-9a-f]{7} HEAD@.\d.: checkout: moving.*|[0-9a-f-]{36}\.sh)$')


def norm(t):  # what each reused slot shows (old shallow line, HEAD reflog, fsck) is left out unless PV_ALL is set
    if os.environ.get('PV_ALL'):
        return t
    return '\n'.join(l for l in t.splitlines() if not NOISE.match(l))


def probe(name, dirt, depth, two=None):
    r = Repo('pv-' + name)
    r.commit({**BASE, '.github/workflows/w.yml': yml(dirt, depth)}); r.commit({'a.txt': 'one\nx\n'})
    r.commit({'a.txt': 'one\n'})
    p1, _ = r.run()
    r.commit(two or {'b.txt': 'two2\n'})
    p2, s2 = r.run(); p0, s0 = r.run(slots=False)
    p3, s3 = r.run()
    d = [l for l in difflib.unified_diff(norm(s0).splitlines(), norm(s2).splitlines(), 'slots0', 'slots', lineterm='', n=0) if not l.startswith('@@')]
    print('#### %s depth=%s exit run1=%s run2=%s run3=%s slots0=%s' % (name, depth, p1.returncode, p2.returncode, p3.returncode, p0.returncode))
    for l in d[:40]:
        print('   ', l[:200])
    for lab, p in (('run1', p1), ('run2', p2), ('run3', p3), ('slots0', p0)):
        if p.returncode:
            print('  ', lab, steps(p)[:1200])
    if not os.environ.get('PV_KEEP'):
        shutil.rmtree(r.d, ignore_errors=True)
    sys.stdout.flush()


KNOWN = ('fifo_root', 'fifo_tracked_dir', 'fifo_ignored', 'socket', 'filter_local', 'filter_add', 'info_attr', 'chown', 'chown_all', 'desc',
         'nested_gitlink_files', 'hardlink', 'reset_soft', 'alt', 'split_index', 'autocrlf', 'worktreecfg', 'trustctime')


def mutate(R, r, i):
    fs = [f for f in r.g('ls-files', '-z').split('\0') if f and not f.startswith('.github')]
    log = []
    for _ in range(R.choice([1, 2, 4])):
        f = R.choice(fs); p = os.path.join(r.d, f); op = R.choice('edit rename case mode link dir del attr ignore bin new crlf revert link2dir'.split())
        inside(r.d, p)
        if os.path.islink(p) or os.path.realpath(os.path.dirname(p)) != os.path.join(os.path.realpath(r.d), os.path.dirname(f)).rstrip('/'):
            continue
        try:
            if op == 'edit': r.write({f: 'e%d\n' % R.randrange(4)})
            elif op in ('rename', 'case'):
                n = f.swapcase() if op == 'case' else R.choice(['r%d.txt', 'n/x%d.txt', 'sub/r%d.sec']) % R.randrange(5)
                t = inside(r.d, os.path.join(r.d, n)); os.makedirs(os.path.dirname(t), exist_ok=True); os.rename(p, t)
            elif op == 'mode': os.chmod(p, R.choice([0o755, 0o644]))
            elif op == 'link': os.remove(p); os.symlink(R.choice(['b.txt', 'sub', 'nowhere']), p)
            elif op == 'dir': os.remove(p); r.write({f + '/in.txt': 'in\n', f + '/deep/in2': 'in2\n'})
            elif op == 'del': os.remove(p)
            elif op == 'attr': r.write({R.choice(['.gitattributes', 'sub/.gitattributes']): R.choice(['', '*.txt text eol=crlf\n', '*.txt -text\n', '* text=auto\n', '*.sec ident\n', '*.txt working-tree-encoding=UTF-16LE\n'])})
            elif op == 'ignore': r.write({'.gitignore': R.choice(['', '*\n', 'build/\n*.txt\n', 'sub/\n!sub/deep\n'])})
            elif op == 'bin': r.write({f: bytes(R.randrange(256) for _ in range(R.choice([10, 70000])))})
            elif op == 'new': r.write({'n%d/%d.txt' % (R.randrange(3), R.randrange(9)): '$Id$ %d\n' % i})
            elif op == 'crlf': r.write({f: 'a\r\nb\r\n'})
            elif op == 'revert': r.g('checkout', '-q', 'HEAD~1', '--', f)
            elif op == 'link2dir':
                d = os.path.dirname(p)
                if inside(r.d, d) != r.d: shutil.rmtree(d); os.symlink('nowhere', d)
        except (OSError, subprocess.CalledProcessError):
            continue
        log.append(op + ':' + f)
    try:
        r.g('add', '-A', '-f'); r.g('commit', '-q', '--allow-empty', '-m', 'm%d' % i)
    except subprocess.CalledProcessError as e:
        r.g('checkout', '-q', '-f', 'HEAD'); r.g('clean', '-qfdx'); log = ['failed ' + e.stderr[:80]]
    if R.random() < .15 and i > 2: r.g('commit', '-q', '--amend', '--allow-empty', '-m', 'amended%d' % i)
    if R.random() < .1 and i > 3: r.g('reset', '-q', '--hard', 'HEAD~2'); log.append('reset~2')
    return log


def fuzz(seed, n):
    R = random.Random(seed); r = Repo('pv-fuzz%d' % seed); depth = R.choice([0, 1, 1, 2])
    r.commit({**BASE, '.github/workflows/w.yml': yml('eval "$PV_DIRT"', depth)}); r.commit({'a.txt': 'two\n'})
    names = [d for d in DIRT if d not in KNOWN]; hist = []
    for i in range(n):
        dirt = R.sample(names, R.choice([1, 2, 3])); e = {'PV_DIRT': '\n'.join('(' + DIRT[d] + ')' for d in dirt)}
        p1, s1 = r.run(env=e); p0, s0 = r.run(slots=False, env=e)
        f = lambda s: [l for l in norm(s).splitlines() if not re.match(r'^[0-9a-f]{40}$|^ +\d+ (blob|tree|commit|tag)|^(commit-graph|packs|warning in blob)', l)]
        d = [l for l in difflib.unified_diff(f(s0), f(s1), lineterm='', n=0) if l[0] in '+-' and l[1:3] not in ('++', '--')]
        if 'PV_GUARD' in steps(p1) + steps(p0):
            raise SystemExit('PV_GUARD: a step found a link that leaves the workspace')
        if p1.returncode != p0.returncode or d:
            print('seed', seed, 'i', i, 'depth', depth, 'exit', p1.returncode, p0.returncode, 'history', hist[-2:], '\n    ' + '\n    '.join(x[:180] for x in d[:12]), steps(p1)[:400] if p1.returncode else '', flush=True)
        hist.append((mutate(R, r, i), dirt))
    shutil.rmtree(r.d, ignore_errors=True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['fuzz']:
        if os.geteuid() == 0:
            raise SystemExit('fuzz: run it as a user that is not root')
        for s in range(int(sys.argv[2]), int(sys.argv[3])):
            fuzz(s, int(sys.argv[4]) if len(sys.argv) > 4 else 6)
        sys.exit()
    dep = os.environ.get('PV_DEPTH', '1')
    for n in sys.argv[1:] or DIRT:
        try:
            probe(n, DIRT[n], dep)
        except Exception as e:
            print('####', n, 'ERROR', repr(e)[:300])
