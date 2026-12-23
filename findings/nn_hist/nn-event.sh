tree; c 'chore: base of nn-event'
git branch "fx/$N-base"
c 'feat: a one' pkgs/a/x.txt 1
git branch pre
c 'fix: a two' pkgs/a/x.txt 2
git checkout -qb topic HEAD~1
T=$((T+600))
c 'feat: b one' pkgs/b/x.txt 1
git checkout -q "fx/$N"; T=$((T-5400))
c 'docs: a three' pkgs/a/x.txt 3
git checkout -q topic; T=$((T+3000))
c 'feat: b two' pkgs/b/x.txt 2
git checkout -q "fx/$N"; tick
git merge -q --no-ff topic -m 'Merge branch topic'
git checkout -q "fx/$N-base"; c 'chore: main moves on' other.txt 1; git checkout -q "fx/$N"
wf; c 'ci: workflow'
