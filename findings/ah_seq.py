#!/usr/bin/env python3
"""AH: random changes of one clone between runs: the used slot must give what a run without slots gives.

AH_ROOT=... ah_seq.py <label> <lci> <first seed> <seconds> [steps] [event]     (needs ah_shapes.py hub in the same AH_ROOT)
Prints each difference between `--isolate` (slot of the runs before) and `--isolate` with LCI_SLOTS=0 in the same state.
"""
import json, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_shapes as S, ah_cmp as C  # noqa: E402

START = ['', 'refs=single', 'refs=localbase', 'layout=worktree', 'layout=bareworktree', 'layout=sepdir', 'layout=reference', 'hist=depth1', 'hist=depth1all', 'hist=depth2', 'cfg=autocrlf',
         'sub=init', 'refs=packed', 'layout=detached', 'pushed=new', 'hist=unshallowed', 'cfg=index4', 'remote=none']


def sh(s):
    return lambda p, i: S.subprocess.run(['bash', '-c', 'N=%d; BASE=%s; T=%s; B=$(git symbolic-ref -q --short HEAD || echo d)\n%s' % (i, S.B, S.T, s)], cwd=p, env=S.env(tag=i % 60), capture_output=True, text=True)


MUT = {
    'none': 'true', 'commit': 'echo $N >> a.txt; git commit -qam "c $N"', 'commit3': 'for x in 1 2 3; do echo $N$x >> src/m.txt; git commit -qam "c $N $x"; done', 'amend': 'git commit -q --amend --allow-empty -m "am $N"',
    'prune': 'git commit -q --amend --allow-empty -m "pr $N"; git reflog expire --expire=now --all; git gc -q --prune=now', 'back': 'git reset -q --hard HEAD~1', 'newbranch': 'git switch -qc topic/$N', 'rename': 'git branch -m ren-$N',
    'tobase': 'git switch -qC $BASE origin/$BASE', 'totopic': 'git switch -q $T', 'detach': 'git switch -q --detach', 'tag': 'git tag ah-t$N; git tag -am x ah-a$N HEAD~1', 'tagmove': 'git tag -f ah-v1 HEAD; git tag -d ah-v2',
    'gc': 'git gc -q', 'packrefs': 'git pack-refs --all', 'unshallow': 'git fetch -q --unshallow', 'shallow': 'git fetch -q --depth=1 origin; git reflog expire --expire=now --all; git gc -q --prune=now', 'deepen': 'git fetch -q --deepen=1',
    'edit': 'echo e$N >> docs/d.txt; echo n > new$N.txt', 'clean': 'git reset -q --hard; git clean -fdq', 'attrs': 'echo "*.txt text eol=crlf" > .gitattributes; git add -A; git commit -qm "attrs $N"', 'noattrs': 'git rm -qf .gitattributes; git commit -qm "noattrs $N"',
    'crlf': 'git config core.autocrlf true', 'nocrlf': 'git config --unset core.autocrlf', 'basemove': 'git update-ref refs/remotes/origin/$BASE HEAD~1', 'prunerem': 'for r in $(git for-each-ref --format="%(refname)" refs/remotes/origin/fx/ah-other refs/remotes/origin/fx/ah-shapes-more); do git update-ref -d $r; done',
    'staleref': 'git update-ref refs/remotes/origin/fx/ah-shapes-more/deep$N HEAD', 'fetchall': 'git fetch -q --prune origin "+refs/heads/*:refs/remotes/origin/*" --tags --force', 'dirfile': 'git rm -rqf docs; echo f > docs; git add -A; git commit -qm "df $N"',
    'filedir': 'rm -rf docs; mkdir docs; echo d > docs/d.txt; git add -A; git commit -qm "fd $N"', 'link': 'rm -rf a.txt; ln -s src a.txt; git add -A; git commit -qm "link $N"', 'unlink': 'rm -rf a.txt; echo $N > a.txt; git add -A; git commit -qm "unlink $N"',
    'chmod': 'chmod +x src/m.txt; git commit -qam "x $N"', 'case': 'git mv src/m.txt src/M.txt; git commit -qm "case $N"', 'subrm': 'git rm -qf lib; rm -rf lib; echo l > lib; git add -A; git commit -qm "subrm $N"', 'submove': 'git update-index --cacheinfo 160000,$(git -C lib rev-parse HEAD~1 2>/dev/null || git rev-parse HEAD:lib),lib; git commit -qm "sm $N"; git submodule update -q 2>/dev/null',
    'merge': 'git merge -q --no-edit origin/$BASE', 'nested': 'mkdir -p nest$N; git init -q nest$N; touch nest$N/x', 'ignored': 'echo i > y.log; mkdir -p build; echo b > build/b', 'orphan': 'git switch -q --orphan o$N; echo o > o.txt; git add -A; git commit -qm "o $N"',
    'mode': 'git config core.fileMode false; chmod 755 a.txt', 'stash': 'echo s >> a.txt; git stash -q', 'many': 'for x in $(seq 60); do echo $x$N > src/f$x.txt; done; git add -A; git commit -qm "many $N"', 'delmany': 'git rm -qf src/f1*.txt; git commit -qm "del $N"',
}


def main():
    label, binp, seed, secs = sys.argv[1], os.path.abspath(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
    steps = int((sys.argv[5:] or ['7'])[0]); S.TMP = 'tmp/' + label; os.makedirs(f'{S.R}/{S.TMP}', exist_ok=True); os.makedirs(f'{S.R}/res', exist_ok=True)
    end = time.time() + secs; n = 0
    while time.time() < end:
        r = random.Random(seed); w = f'{S.R}/w/{label}'; S.rm(w); os.makedirs(w)
        st = r.choice(START); p, home = S.make(w + '/ah-shapes', S.shape(st)); hist = []
        for i in range(steps):
            m = 'none' if i == 0 else r.choice(list(MUT)); hist.append(m); sh(MUT[m])(p, i + 1)
            if S.g(p, 'rev-parse', '-q', '--verify', 'HEAD:.github/workflows/w.yml', check=False) == '':
                S.g(p, 'checkout', '-q', S.T, '--', '.github', check=False); S.g(p, 'commit', '-qm', 'wf', check=False)
            ex = ['--job', ','.join(r.sample([j[0] for j in S.G.JOBS], 9))] if i else []
            a = S.lci(binp, p, home, 'push', 'iso', ex); b = S.lci(binp, p, home, 'push', 'iso0', ex); n += 1
            d = C.diff(b, a)
            if d or a.get('exit') not in (0, 1):
                print(f'seed {seed} [{st}] {hist}: exit {a.get("exit")} {str(a.get("error"))[:200]}')
                print('\n'.join(l[:500] for l in C.grouped(d)), flush=True)
        S.rm(f'{S.R}/{S.TMP}'); os.makedirs(f'{S.R}/{S.TMP}'); print('done', seed, st, hist, flush=True); seed += 1
    print('steps', n)


main()
