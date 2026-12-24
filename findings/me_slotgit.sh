# usage: bash me_slotgit.sh <new folder> (private HOME); compares the git state that a job sees in a reused slot and with LCI_SLOTS=0, over 20 commits
mkdir "$1" && cd "$1" || exit 1; mkdir p; cd p; git init -q -b main; git remote add origin https://github.com/example/r.git; mkdir -p .github/workflows sub
wf() { cat > .github/workflows/ci.yml <<Y
on: push
jobs:
  probe:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: $1$2}
      - run: |
          echo "DIFF::log=\$(git log --oneline | wc -l) shallow=\$(git rev-parse --is-shallow-repository) desc=\$(git describe --tags 2>&1 | head -1)"
          echo "DIFF::refs=\$(git for-each-ref --format='%(refname)=%(objectname:short)' | tr '\n' ' ')"
          echo "DIFF::status=\$(git status --porcelain --ignored | tr '\n' ' ') files=\$(git ls-files | wc -l) flags=\$(git ls-files -v | grep -v '^H' | tr '\n' ' ') ls=\$(find . -path ./.git -prune -o -type f -print | sort | tr '\n' ' ')"
          echo "DIFF::conf=\$(git config --local --list | grep -v 'http\|url\|repositoryformat\|remote\|branch' | sort | tr '\n' ' ')"
          echo "DIFF::git=\$(ls .git | grep -v 'index\|logs\|FETCH' | tr '\n' ' ') info=\$(cat .git/info/exclude .git/info/attributes 2>/dev/null | grep -v '^#' | tr '\n' ' ') hooks=\$(ls .git/hooks | grep -v sample | tr '\n' ' ') stash=\$(git stash list | wc -l) notes=\$(git notes list 2>/dev/null | wc -l) wt=\$(git worktree list | wc -l) replace=\$(git replace -l | wc -l) rerere=\$(ls .git/rr-cache 2>/dev/null | wc -l) mode=\$(stat -c %a a.sh) link=\$(readlink l || echo none)"
      - run: |
          git config user.name x; git config user.email x@example.invalid
          git config --local x.y z; git config core.hooksPath h; git tag tmp; git branch side; echo '*.txt' >> .git/info/exclude; mkdir -p .git/info; echo '*.sh binary' > .git/info/attributes
          git notes add -m n; git worktree add -q \$RUNNER_TEMP/wt side; echo 1 >> a.txt; git stash -q; git config core.fileMode false; git config core.autocrlf true; echo exit 1 > .git/hooks/post-checkout; chmod +x .git/hooks/post-checkout
          git update-index --assume-unchanged a.txt; git update-index --skip-worktree b.txt; echo dirty > a.txt; echo dirty > b.txt; git bisect start -q; mkdir -p ign/x; echo 1 > ign/x/f; git init -q ign/repo; chmod 400 a.sh; git config rerere.enabled true; git replace HEAD HEAD~1 2>/dev/null || true; touch .git/index.lock .git/HEAD.lock
Y
}
r() { for m in slot fresh; do [ $m = fresh ] && export LCI_SLOTS=0 || unset LCI_SLOTS; $LCI run --isolate --no-cache --json > ../o.json; python3 -c "
import json,glob,os;r=json.load(open('../o.json'))['result'];d=max(glob.glob('.git/lci/runs/*/'),key=os.path.getmtime);t=''.join(open(f).read() for f in sorted(glob.glob(d+'**/*.log',recursive=True)));print('\n'.join(sorted({l for l in t.splitlines() if l.startswith('DIFF')})))
print(r['jobs'][0]['status'],[x['tail'][-3:] for x in r.get('failures') or []])" > ../$m.txt; done; if diff ../slot.txt ../fresh.txt > ../d.txt; then echo "$1 same: $(tail -1 ../slot.txt | cut -c1-250)"; else echo "$1 DIFF"; cut -c1-700 ../d.txt; fi; }
LCI=lci; echo 1 > a.txt; echo 1 > b.txt; echo 'echo a' > a.sh; echo '/ign' > .gitignore; echo 1 > sub/x; ln -s a.txt l; wf 0; git add -A; git commit -qm 1; git tag v1.0; r c1-depth0; r c1-again
echo 2 > a.txt; echo 2 > b.txt; git commit -qam 2; r c2; git tag -d v1.0 >/dev/null; r tagdel; git tag v1.0; r tagmove; wf 1; git commit -qam 3; r depth1; wf 2 ', fetch-tags: true'; git commit -qam 4; r depth2tags
wf 1 ', sparse-checkout: sub'; git commit -qam 5; r sparse; wf 1; git commit -qam 6; r nosparse; chmod +x a.sh; git commit -qam 7; r mode; rm l; mkdir l; echo 1 > l/f; git add -A; git commit -qm 8; r linkdir; git rm -rq l; echo q > l; git add l; git commit -qm 9; r dirfile; mv a.txt A.txt; git add -A; git commit -qm 10; r case; wf 1 ', filter: "blob:none"'; git commit -qam 11; r filter; wf 0; git commit -qam 12; r depth0
wf 1 ', path: "."'; git commit -qam 13; r path; git checkout -q --orphan o; git commit -qm orphan; r orphan; git checkout -q main; git checkout -q -b f HEAD~5; echo z > z; git add z; git commit -qm z; git checkout -q main; git merge -q --no-edit f; r merge
