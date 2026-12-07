#!/usr/bin/env bash
# Tree states vs the guard of `lci status --json --local` (what a plain post would do now).
# Run inside a clone on a commit with a passing recorded full run. Restores each state.
set -u
g() { lci status --json --local | python -c "import json,sys;d=json.load(sys.stdin);r=d.get('result') or {};gd=r.get('guard');print('  guard:', gd and gd.get('code'), '|', (gd or {}).get('message','')[:110])"; }
echo "== clean"; g
echo "== untracked (not ignored)"; echo x > untracked.txt; g; rm untracked.txt
echo "== untracked ignored via info/exclude"; echo 'xg-ign.txt' >> .git/info/exclude; echo x > xg-ign.txt; g; rm xg-ign.txt
echo "== staged new file"; echo x > staged.txt; git add staged.txt; g; git rm -q --cached staged.txt; rm staged.txt
echo "== staged edit, work tree back to HEAD content"; printf 'bad\n' > state.txt; git add state.txt; git checkout -q HEAD -- state.txt 2>/dev/null; git restore --worktree state.txt 2>/dev/null; git status --short; g; git reset -q; git checkout -q -- state.txt
echo "== stash entry"; printf 'bad\n' > state.txt; git stash -q; git stash list | head -1; g; git stash drop -q
echo "== assume-unchanged edit"; git update-index --assume-unchanged state.txt; printf 'bad\n' > state.txt; g; git update-index --no-assume-unchanged state.txt; git checkout -q -- state.txt
echo "== skip-worktree edit"; git update-index --skip-worktree state.txt; printf 'bad\n' > state.txt; g
echo "== skip-worktree deleted (no sparse checkout)"; rm state.txt; git config --get core.sparseCheckout; g; git update-index --no-skip-worktree state.txt; git checkout -q -- state.txt
echo "== file mode change"; git config core.filemode true; git update-index --chmod=+x state.txt 2>/dev/null; git status --short; g; git update-index --chmod=-x state.txt; git config --unset core.filemode
git status --short
