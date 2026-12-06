#!/usr/bin/env python3
"""local.py with a local setup of the clone before lci runs, and an optional second run.

Usage: as local.py. Environment:
  ZC_CFG  base64 of JSON {"setup": [...], "twice": bool}
          setup ops (in order): pack (git pack-refs --all --prune), symref (HEAD -> refs/heads/zc-alias
          -> the branch), detach (annotated tag zc-t1 at HEAD, git checkout zc-t1), worktree (detach the
          clone, git worktree add <work>-wt <branch>, lci runs there), ignored (build/zc-ignored.o),
          untracked (zc-untracked.txt)
  ZC_RUN1 file for the stdout of the first lci run (twice only)
The branch argument may be "b64:<base64 of the utf-8 name>" (unicode through wsl.exe).
"""
import base64, json, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local  # noqa: E402

_run = subprocess.run
CFG = json.loads(base64.b64decode(os.environ.get('ZC_CFG') or 'e30=').decode())
if sys.argv[2].startswith('b64:'):
    sys.argv[2] = base64.b64decode(sys.argv[2][4:]).decode('utf-8')
BRANCH = sys.argv[2]


def git(work, *a):
    return _run(['git', '-C', work] + list(a), check=True, capture_output=True, text=True, encoding='utf-8').stdout.strip()


def setup(work):
    cwd = work
    for op in CFG.get('setup', []):
        if op == 'pack':
            git(work, 'pack-refs', '--all', '--prune')
            assert not os.path.exists(os.path.join(work, '.git', 'refs', 'heads', *BRANCH.split('/'))), 'loose ref left'
        elif op == 'symref':
            git(work, 'symbolic-ref', 'refs/heads/zc-alias', 'refs/heads/' + BRANCH)
            git(work, 'symbolic-ref', 'HEAD', 'refs/heads/zc-alias')
        elif op == 'detach':
            git(work, '-c', 'user.name=zc', '-c', 'user.email=zc@example.invalid', 'tag', '-a', 'zc-t1', '-m', 't1')
            git(work, 'checkout', '-q', 'zc-t1')
        elif op == 'worktree':
            wt = work + '-wt'
            if os.path.exists(wt):
                shutil.rmtree(wt, ignore_errors=True)
            git(work, 'checkout', '-q', '--detach')
            git(work, 'worktree', 'add', '-q', wt, BRANCH)
            cwd = wt
        elif op == 'ignored':
            os.makedirs(os.path.join(cwd, 'build'), exist_ok=True)
            open(os.path.join(cwd, 'build', 'zc-ignored.o'), 'w').write('obj\n')
        elif op == 'untracked':
            open(os.path.join(cwd, 'zc-untracked.txt'), 'w').write('untracked\n')
        else:
            raise SystemExit('unknown setup op ' + op)
    print('zc setup', CFG.get('setup'), 'HEAD:', open(os.path.join(work, '.git', 'HEAD')).read().strip(), file=sys.stderr)
    return cwd


def run(cmd, *a, **kw):
    if isinstance(cmd, list) and len(cmd) > 1 and os.path.basename(cmd[0]).lower().startswith('lci') and cmd[1] == 'run':
        kw['cwd'] = setup(kw.get('cwd'))
        if CFG.get('twice'):
            p1 = _run(cmd, *a, **kw)
            if os.environ.get('ZC_RUN1'):
                open(os.environ['ZC_RUN1'], 'w', encoding='utf-8').write(p1.stdout)
    return _run(cmd, *a, **kw)


subprocess.run = run
local.subprocess.run = run

if __name__ == '__main__':
    local.main()
