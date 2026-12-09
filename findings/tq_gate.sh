#!/usr/bin/env bash
# TQ: push-gate checks for #219 #221 #223 #224 #225 without lci push / lci post (only lci run + lci status --local).
# Usage: findings/tq_gate.sh <lci> <scratch-dir> [case...]   cases: c219 c221 c223 c224 c225 (default all)
# Local repos from fixtures/xg-gate, no remote. Set LCI_STATE_DIR / LCI_ACTIONS_DIR before.
set -u
LCI=$1; W=$2; shift 2
CASES=${*:-c219 c220 c221 c223 c224 c225}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PY=${PY:-python}
mkdir -p "$W"
G() { git -c user.name=tq -c user.email=tq@example.invalid "$@"; }
mk() { rm -rf "$W/$1"; cp -r "$ROOT/fixtures/xg-gate" "$W/$1"; cd "$W/$1" || exit 1
  git init -q -b main . && git config core.autocrlf false && G add -A && G commit -qm "xg-gate base"; }
summ() { $PY -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'));r=d.get('result') or {}
e=d.get('error');print('  run: exit', sys.argv[2], 'ok', d.get('ok'), 'error', e and (e.get('code'), (e.get('message') or '')[:160]))
print('  gaps:', [(g['id'], g.get('reason')) for g in r.get('gaps') or []], 'parity:', r.get('parity'))
print('  workspace:', r.get('workspace'), 'event:', r.get('event'))
for w in r.get('warnings') or []: print('  warn:', str(w)[:200])" "$1" "$2"; }
st() { "$LCI" status --json --local > "$W/st.json"; $PY -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'));r=d.get('result') or {}
gd=r.get('guard');print('  guard:', gd and gd.get('code'), '|', (gd or {}).get('message','')[:200])
loc=r.get('local') or {}
print('  local:', {k: loc.get(k) for k in ('ok','event','description','summary','state') if k in loc})
print('  keys:', sorted(r.keys()))" "$W/st.json"; }
for c in $CASES; do
  echo "######## $c"
  case $c in
  c219)
    mk c219; printf 'bad\n' > state.txt; G commit -qam "state bad: ci/check fails"
    printf '.lci.yml\n' >> .git/info/exclude; printf 'skip_jobs: [ci.yml/check]\n' > .lci.yml
    echo "  git status: [$(git status --porcelain)]"
    "$LCI" run --json --parallel 1 > "$W/c219.json"; summ "$W/c219.json" $?; st
    echo "  -- committed .lci.yml, --strict"
    sed -i '/^\.lci\.yml$/d' .git/info/exclude; G add .lci.yml; G commit -qm "commit skip_jobs"
    "$LCI" run --json --strict --parallel 1 > "$W/c219b.json"; summ "$W/c219b.json" $?; st ;;
  c220)
    # lci run --isolate (not push) on a clean tree; state.txt is changed to ok 5 s after the start and restored at 19 s.
    mk c220; git checkout -q -b fx/xg-slow1; printf 'bad\n' > state.txt; G commit -qam "state bad: ci fails"
    ( sleep 5; printf 'ok\n' > state.txt; sleep 14; git checkout -- state.txt ) &
    "$LCI" run --json --isolate --no-cache --parallel 1 --os-policy strict > "$W/c220.json"; rc=$?; wait
    summ "$W/c220.json" $rc; echo "  git status after: [$(git status --porcelain)]"
    $PY -c "
import json,sys,os,re
d=json.load(open(sys.argv[1],encoding='utf-8'));r=d.get('result') or {}
rj=os.path.join(r.get('log_dir') or '','result.json')
f=json.load(open(rj,encoding='utf-8')) if os.path.exists(rj) else r
for j in f.get('jobs',[]):
  for l in j.get('legs') or []:
    mk={}
    for s in l.get('steps') or []:
      p=os.path.join(r.get('log_dir') or '',s.get('log') or '')
      if s.get('log') and os.path.isfile(p): mk.update(re.findall(r'DIFF::([A-Za-z0-9_.-]+)=(.*?)\s*$',open(p,encoding='utf-8',errors='replace').read(),re.M))
    print('  ', j['key'], l.get('name'), l.get('status'), l.get('reason'), mk)" "$W/c220.json" ;;
  c221)
    mk c221; echo blocked > blocker.txt; G add blocker.txt; G commit -qm blocker
    git update-index --skip-worktree blocker.txt; rm blocker.txt
    echo "  git status: [$(git status --porcelain)] sparse: [$(git config core.sparseCheckout)]"
    "$LCI" run --json --parallel 1 --isolate=false > "$W/c221.json"; summ "$W/c221.json" $?; st ;;
  c223)
    mk c223; mkdir -p .github/workflows
    printf 'name: osonly\non: push\njobs:\n  lin:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo linux-only; exit 1\n' > .github/workflows/osonly.yml
    G add -A; G commit -qm "osonly: ubuntu job fails"
    printf '.lci.yml\n' >> .git/info/exclude; printf 'accept_skips: ["runs-on:ubuntu-latest"]\n' > .lci.yml
    echo "  git status: [$(git status --porcelain)]"
    printf 'accept_skips: ["runs-on:ubuntu-latest", "job:osonly.yml/lin"]\n' > .lci.yml
    "$LCI" run --json --parallel 1 --os-policy strict > "$W/c223.json"; summ "$W/c223.json" $?; st ;;
  c224)
    mk c224; printf 'bad\n' > state.txt; G commit -qam "state bad: ci fails on push"
    "$LCI" run --json --event workflow_dispatch --parallel 1 > "$W/c224.json"; summ "$W/c224.json" $?; st ;;
  c225)
    rm -rf "$W/c225src" "$W/c225"; mk c225src; echo 1 > n.txt; G add n.txt; G commit -qm two; echo 2 > n.txt; G commit -qam three
    cd "$W" || exit 1; git clone -q --depth 1 "file://$W/c225src" c225; cd c225 || exit 1
    echo "  shallow: $(git rev-parse --is-shallow-repository)"; git checkout -q -b t; echo x > t.txt; G add t.txt; G commit -qm t
    "$LCI" run --json --isolate --parallel 1 > "$W/c225.json"; summ "$W/c225.json" $?
    $PY -c "
import json,sys,os
d=json.load(open(sys.argv[1],encoding='utf-8'));r=d.get('result') or {}
rj=os.path.join(r.get('log_dir') or '','result.json')
f=json.load(open(rj,encoding='utf-8')) if os.path.exists(rj) else r
for j in f.get('jobs',[]):
  for l in j.get('legs') or []: print('  ', j['key'], l.get('name'), l.get('status'), l.get('reason'))" "$W/c225.json" ;;
  esac
done
