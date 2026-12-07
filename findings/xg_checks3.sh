#!/usr/bin/env bash
# Third batch: changes during a slow run (fx/xg-slow* on the xg-v2 fixture), dirty submodule.
set -u
PY=${PY:-python3}
SUBSRC=${1:?absolute path of a git repo to use as a submodule}
g() { lci status --json --local | $PY -c "import json,sys;d=json.load(sys.stdin);r=d.get('result') or {};gd=r.get('guard');print('  guard:', gd and gd.get('code'), '|', (gd or {}).get('message','')[:120])"; }
secs() { $PY -c "import json,sys;r=json.load(open(sys.argv[1]))['result'];print('  run', r['sha'][:12], 'ok', r['ok'], 'seconds', r.get('seconds'))" "$1"; }

echo "== 9b. commit (new content) made during the run and left in place"
git checkout -q -b fx/xg-slow9b xg-v2; git commit -q --allow-empty -m "xg slow9b"
( sleep 5; printf 'bad\n' > state.txt; git commit -qam "xg slow9b during run"; echo "  committed during run" ) &
lci run --json > ../c9b.json; echo "  exit=$?"; wait; secs ../c9b.json; g
git reset -q --hard HEAD~1; echo "  after git reset --hard to the tested commit:"; g

echo "== 9c. branch switch during the run (same SHA)"
git checkout -q -b fx/xg-slow9c xg-v2; git commit -q --allow-empty -m "xg slow9c"
( sleep 5; git checkout -q -b fx/xg-slow9c-other; echo "  switched during run" ) &
lci run --json > ../c9c.json; echo "  exit=$?"; wait; secs ../c9c.json; echo "  on $(git branch --show-current):"; g

echo "== 9c2. branch switch to another commit during the run, then back"
git checkout -q fx/xg-slow9c
( sleep 5; git checkout -q fx/xg-ev1 2>/dev/null; sleep 3; git checkout -q fx/xg-slow9c; echo "  switched away and back during run" ) &
lci run --json --no-cache > ../c9c2.json; echo "  exit=$?"; wait; secs ../c9c2.json; g

echo "== 9d. dirty submodule"
git checkout -q -b fx/xg-sub xg-v2
git -c protocol.file.allow=always submodule add -q "$SUBSRC" sub && git commit -qm "xg sub local only"
echo "  clean: [$(git status --porcelain)]"; g
f=$(git -C sub ls-files | head -1); echo x >> "sub/$f"; echo "  edit in submodule ($f):"; g
git -C sub checkout -q -- "$f"
echo x > sub/xg-new.txt; echo "  untracked file in submodule:"; g
rm sub/xg-new.txt
git -C sub commit -q --allow-empty -m "sub moved"; echo "  submodule at another commit:"; g
git -C sub reset -q --hard HEAD~1
git status --short
