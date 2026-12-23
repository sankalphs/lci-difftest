tree; c 'chore: base of nn-pyver'
git branch "fx/$N-base"
c 'feat: first' src/scmpkg/a.py 'A = 1'
git branch pre
c 'fix: second' src/scmpkg/a.py 'B = 2'
echo 'A thing' > news/12.feature.md; c 'feat: third' src/scmpkg/a.py 'C = 3'
c 'oops not conventional' src/scmpkg/a.py 'D = 4'
wf; c 'ci: workflow'
