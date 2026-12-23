set -e
export GIT_AUTHOR_DATE='2026-01-01T00:00:00Z' GIT_COMMITTER_DATE='2026-01-01T00:00:00Z'
git switch -qc dev
c() { git commit -qam "$1"; }
git commit -q --allow-empty -m 'test: base'
git branch release
for i in 1 2 3; do echo "# note $i" >> notes.txt; git add notes.txt; c "docs: note $i"; done
sed -i 's/len(xs) - 1/len(xs) - 2/' greet.py; c 'refactor: last'        # the planted bug
for i in 4 5; do echo "# note $i" >> notes.txt; c "docs: note $i"; done
sed -i 's/"hello "/"good day "/' greet.py; c 'feat: new greeting'
echo 'def first(xs):
    return xs[0]' > first.py; git add first.py; c 'fix: off by one in first'
git switch -q release; sed -i 's/"hello "/"hi "/' greet.py; c 'fix: short greeting'
