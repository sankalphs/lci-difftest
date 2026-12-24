# usage: bash me_slotfiles.sh <new folder> (private HOME with protocol.file.allow=always); compares the files that a job sees in a reused slot and with LCI_SLOTS=0, over 19 commits
mkdir "$1" && cd "$1" || exit 1; B=$PWD
mkdir lib; cd lib; git init -q; echo 1 > v; git add -A; git commit -qm a; echo 2 > v; echo n > new; git add -A; git commit -qm b; cd ..
mkdir p; cd p; git init -q -b main; git remote add origin https://github.com/example/r.git; mkdir -p .github/workflows dist
cat > .github/workflows/ci.yml <<'Y'
on: push
jobs:
  probe:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {submodules: recursive}
      - run: |
          find . -name .git -prune -o -path ./.github -prune -o \( -type f -o -type l -o -type d -empty \) -print | sort | while read f; do echo "DIFF::$f $(stat -c '%F %a' "$f") $(md5sum < "$f" 2>/dev/null | cut -c1-6)"; done
          echo "DIFF::~sub=$(git submodule status 2>&1 | tr '\n' ' ') status=$(git status --porcelain --ignored | tr '\n' ' ') mods=$(ls .git/modules 2>/dev/null | tr '\n' ' ') cfg=$(git config --local --list | grep submodule | grep -v url | tr '\n' ' ')"
      - run: mkdir -p dist build; echo x > dist/out.js; echo x > build/o; echo x >> a.txt; mkdir -p s; echo dirty > s/v; echo extra > s/extra
Y
r() { for m in slot fresh; do [ $m = fresh ] && export LCI_SLOTS=0 || unset LCI_SLOTS; lci run --isolate --no-cache --json > ../o.json; python3 -c "
import json,glob,os;r=json.load(open('../o.json'))['result'];d=max(glob.glob('.git/lci/runs/*/'),key=os.path.getmtime);t=''.join(open(f).read() for f in sorted(glob.glob(d+'**/*.log',recursive=True)));print('\n'.join(sorted({l for l in t.splitlines() if l.startswith('DIFF')})))
print(r['jobs'][0]['status'],[x['tail'][-3:] for x in r.get('failures') or []])" > ../$m.txt; done; if diff ../slot.txt ../fresh.txt > ../d.txt; then echo "$1 same: $(grep -c DIFF ../slot.txt) $(tail -1 ../slot.txt | cut -c1-150)"; else echo "$1 DIFF"; cut -c1-500 ../d.txt; fi; }
c() { git add -A; git commit -qm "$1"; r "$1"; }
echo a > a.txt; echo t > dist/t.js; echo t > dist/out.js; echo build > .gitignore; c start
echo dist >> .gitignore; git rm -rq --cached dist; c tracked-to-ignored; git add -f dist/t.js; git commit -qm x; r ignored-to-tracked; git reset -q --hard; sed -i d .gitignore; c gitignore-empty
mkdir s; echo in > s/v; c dir; git rm -rqf s; git submodule -q add $B/lib s; git -C s checkout -q HEAD~1; c dir-to-submodule; git -C s checkout -q -; c submodule-bump; git -C s checkout -q HEAD~1; c submodule-back; git mv s s2; c submodule-moved
git rm -qf s2; c submodule-removed; mkdir -p s; echo in > s/v; c submodule-to-dir; rm -rf .git/modules/s; git rm -rqf s; mkdir -p s; c gone; echo '$Format:%h$ $Id$' > id.txt; echo 'id.txt ident' > .gitattributes; c ident; echo 'id.txt -ident' > .gitattributes; c no-ident
echo é > 'ü ä.txt'; echo q > 'q"uo\te'; ln -s nowhere dang; c names; rm dang; mkdir dang; echo 1 > dang/x; c link-to-dir; git revert --no-edit HEAD >/dev/null; r revert; git checkout -q HEAD~8; r detached-old; git checkout -q main; r back
