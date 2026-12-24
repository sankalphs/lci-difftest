#!/usr/bin/env python3
"""AH: does each "undo:" command of a shared run bring the repository back, in every shape of clone?

AH_ROOT=... ah_undo.py <lci> [mess substring] [shape...]      needs ah_shapes.py hub in the same AH_ROOT
A job runs one of MESS in the default mode; then the undo commands of result.warnings run in their order.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ah_shapes as S  # noqa: E402

C = 'git -c user.name=b -c user.email=b@example.invalid '
MESS = {
    'commit': f'echo r >> a.txt; {C}commit -qam rel', 'commitall': f'echo r >> a.txt; git add -A; {C}commit -qm rel', 'amend': f'{C}commit -q --amend --allow-empty -m am',
    'newbranch': f'git switch -qc rel/1; echo r >> a.txt; {C}commit -qam rel', 'newbranch0': 'git switch -qc rel/1', 'detach': 'git checkout -q --detach',
    'tags': f'git tag ah-new; {C}tag -am x ah-new2; {C}tag -f -am moved ah-v1; git tag -d ah-v2', 'config': 'git config user.name bot; git config core.x 1; git config --add remote.origin.fetch +refs/x/*:refs/x/*; git config http.https://github.com/.extraheader "AUTHORIZATION: basic eDp5"',
    'worktree': 'git worktree add -q ../ahwt -b pages; git worktree add -q --detach "../ah wt2"', 'stash': 'echo s >> a.txt; git stash -q', 'reset': 'git reset -q --hard HEAD~1',
    'softreset': 'git reset -q --soft HEAD~1', 'branches': 'git branch tmp; git branch -f fx/ah-local-only HEAD~1; git branch -m tmp tmp2', 'rename': 'git branch -m renamed',
    'switch': f'git checkout -q {S.B}', 'switchnew': f'git checkout -q -B {S.B} HEAD~1', 'delbranch': f'git checkout -q --detach; git branch -qD {S.T}',
    'rmremote': 'git remote rename origin old; git remote add origin https://github.com/ah-org/other', 'sub': 'git submodule update -q --init', 'sparse': 'git sparse-checkout set src',
    'unshallow': 'git fetch -q --unshallow || git fetch -q', 'upstream': 'git branch --unset-upstream; git branch -u origin/' + S.B, 'merge': f'{C}merge -q --no-edit origin/{S.B}',
    'abort': 'git merge --abort; git rebase --abort', 'cont': f'git add -A; {C}commit -qm c; GIT_EDITOR=true {C}rebase --continue', 'refs': 'git update-ref refs/ah/x HEAD; git notes add -m n; git symbolic-ref refs/ah/s refs/heads/' + S.T,
    'cfgwt': 'git config extensions.worktreeConfig true; git config --worktree ah.x new', 'hidden': 'git update-index --assume-unchanged a.txt; git update-index --skip-worktree src/m.txt', 'index': 'git add -A; git rm -q --cached docs/d.txt',
    'bisect': 'git bisect start -q HEAD HEAD~2', 'fetchtag': 'git fetch -q --force origin "+refs/tags/*:refs/tags/*"', 'gc': 'git pack-refs --all; git gc -q',
}
SHAPES = ['', 'layout=worktree', 'layout=bareworktree', 'layout=worktreedet', 'layout=detached', 'state=rebase', 'state=merge', 'state=dirty', 'cfg=wtconfig', 'sub=init', 'layout=space', 'refs=localbase', 'hist=depth1', 'state=stash', 'pushed=new']


def snap(p, home):
    q = lambda *a: S.g(p, *a, check=False, home=home)
    s = {'head': q('symbolic-ref', '-q', 'HEAD') + ' ' + q('rev-parse', 'HEAD'), 'refs': '\n'.join(l for l in q('for-each-ref', '--format=%(refname) %(objectname) %(symref)').split('\n') if 'refs/remotes/' not in l),
         'config': '\n'.join(sorted(q('config', '--local', '--list').split('\n'))), 'wtconfig': q('config', '--worktree', '--list'), 'worktrees': q('worktree', 'list'), 'stash': q('stash', 'list'),
         'status': q('status', '--porcelain=v2', '--branch'), 'flags': q('ls-files', '-v'), 'state': q('status').split('\n')[0:3], 'shallow': q('rev-parse', '--is-shallow-repository')}
    s['files'] = subprocess.run("find . -path ./.git -prune -o -type f -print | LC_ALL=C sort | xargs -d '\\n' sha1sum", shell=True, cwd=p, capture_output=True, text=True).stdout
    return s


def main():
    binp, sub, shapes = os.path.abspath(sys.argv[1]), (sys.argv[2:] or [''])[0], sys.argv[3:] or SHAPES
    S.TMP = 'tmp/undo'; os.makedirs(f'{S.R}/tmp/undo', exist_ok=True)
    out = {}
    for sh in shapes:
        for m, script in MESS.items():
            if sub and sub != m:
                continue
            w = f'{S.R}/w/undo'; S.rm(w); os.makedirs(w)
            p, home = S.make(w + '/ah-shapes', S.shape(sh))
            S.wr(w, 'mess.sh', 'set +e\n' + script + '\nexit 0\n')
            a = snap(p, home)
            q = subprocess.run([binp, 'run', '--json', '--no-cache', '--os-policy', 'strict', '--workflow', 'mess'], cwd=p, env=S.env(home, AH_MESS=w + '/mess.sh'), capture_output=True, text=True)
            j = json.loads(q.stdout)
            ws = [x for x in j.get('result', {}).get('warnings') or [] if x.startswith('repository: ')]
            b = snap(p, home)
            undo = [x.split('; undo: ', 1)[1] for x in ws if '; undo: ' in x]
            errs = []
            for u in undo:
                r = subprocess.run(['bash', '-c', u], cwd=p, env=S.env(home), capture_output=True, text=True)
                if r.returncode:
                    errs.append(f'{u} => {r.returncode} {r.stderr.strip()[:200]}')
            c = snap(p, home)
            left = [k for k in a if a[k] != c[k]]
            chg = [k for k in a if a[k] != b[k]]
            k = f'{sh or "base"} / {m}'
            out[k] = {'warn': ws, 'errs': errs, 'changed': chg, 'left': {x: [a[x], c[x]] for x in left}, 'exit': q.returncode}
            print(k, '| changed', ','.join(chg), '| left', ','.join(left), '| errs', errs, flush=True)
    json.dump(out, open(f'{S.R}/undo-{os.getpid()}.json', 'w'), indent=1)


main()
