#!/usr/bin/env bash
# Second batch of xg checks (run inside the Windows scratch clone xgw, from its root).
set -u
g() { lci status --json --local | python -c "import json,sys;d=json.load(sys.stdin);r=d.get('result') or {};gd=r.get('guard');print('  guard:', gd and gd.get('code'), '|', (gd or {}).get('message','')[:120])"; }
j() { python -c "
import json,sys;d=json.load(open(sys.argv[1]));r=d.get('result') or {}
e=d.get('error');print('  error:', e and (e['code'], e['message'][:150]))
run=r.get('run') or (r if 'summary' in r and 'sha' in r else None)
print('  run:', run and (run['sha'][:12], run['ok'], run.get('workspace'), 'full', run.get('full'), 'passed', run['summary']['jobs_passed'], 'cached', run['summary']['legs_cached']))
if 'gaps' in r: print('  gaps:', [x['id'] for x in r['gaps']], 'parity:', (r.get('parity') or {}).get('status'))
print('  push:', r.get('push') and r['push']['args'])
p=r.get('post');print('  post:', p and (p['sha'][:12], [(s['context'],s['state'],s['description']) for s in p['statuses']]))" "$1"; }
reasons() { python -c "
import json,sys,glob,os
d=json.load(open(sys.argv[1]))
for jb in d['jobs']: print('   ', jb['key'], jb['status'], jb.get('reason'))" ".git/lci/runs/$1/result.json"; }

echo "== 2. finding 4 with --isolate (skip-worktree + deleted blocker.txt)"
git checkout -q fx/xg-sw1
git update-index --skip-worktree blocker.txt; rm -f blocker.txt; echo "  status: [$(git status --porcelain)]"
lci run --json --isolate --no-cache > ../c2-sw-iso.json; echo "  exit=$?"; j ../c2-sw-iso.json
git update-index --no-skip-worktree blocker.txt; git checkout -q -- blocker.txt

echo "== 3. committed .lci.yml with skip_jobs, push --strict"
sed -i '/^\.lci\.yml$/d' .git/info/exclude
git checkout -q -b fx/xg-cfg3 fx/xg-cfg1
printf 'skip_jobs: [ci.yml/check]\n' > .lci.yml; git add .lci.yml; git commit -qm "xg cfg3: committed skip_jobs (ci fails)"
echo "  committed: $(git ls-files .lci.yml)"
lci push --json --strict > ../c3.json; echo "  exit=$?"; j ../c3.json
RID=$(python -c "import json;print(json.load(open('../c3.json'))['result']['run']['run_id'])"); reasons "$RID"

echo "== 4. lci run --event workflow_dispatch, then status (no push)"
git checkout -q -b fx/xg-ev4 fx/xg-ev1; git commit -q --allow-empty -m "xg ev4 local only"
lci run --json --event workflow_dispatch > ../c4.json; echo "  exit=$?"; j ../c4.json; g

echo "== 5. two destinations, one is prod"
git checkout -q -b fx/xg-dev5 fx/xg-dev1; git commit -q --allow-empty -m "xg dev5"
lci push --json -- origin HEAD:refs/heads/fx/xg-dev5 HEAD:refs/heads/fx/xg-prod5 > ../c5.json; echo "  exit=$?"; j ../c5.json
RID=$(python -c "import json;print(json.load(open('../c5.json'))['result']['run']['run_id'])")
lci plan --json -- 2>/dev/null | python -c "import json,sys;d=json.load(sys.stdin);r=d['result'];[print('    plan', w.get('file'), w.get('selected'), w.get('filter_notes')) for w in r.get('workflows',[])]" 2>/dev/null || true
reasons "$RID"

echo "== 6. lci run --job only (new commit)"
git checkout -q -b fx/xg-job6 fx/xg-dev1; git commit -q --allow-empty -m "xg job6 local only"
lci run --json --job check > ../c6.json; echo "  exit=$?"; j ../c6.json; g
echo "  --failed after a failing full run:"
git checkout -q -b fx/xg-job7 fx/xg-ev1; git commit -q --allow-empty -m "xg job7 local only"
lci run --json > ../c7a.json; echo "  full exit=$?"
printf 'ok\n' > state.txt; git commit -qam "xg job7 fix"
lci run --json --failed > ../c7b.json; echo "  --failed exit=$?"; j ../c7b.json; g

echo "== 9a. lci post with no prior run (new commit, no run)"
git checkout -q -b fx/xg-none fx/xg-dev1; git commit -q --allow-empty -m "xg none local only"
lci post --json > ../c9a.json; echo "  exit=$?"; j ../c9a.json

echo "== 9b. commit made during the run and left in place"
git checkout -q -b fx/xg-slow9 fx/xg-dev1; git commit -q --allow-empty -m "xg slow9"
( sleep 6; git commit -q --allow-empty -m "xg slow9 during run"; echo "  committed during run" ) &
lci run --json > ../c9b.json; echo "  exit=$?"; wait; j ../c9b.json; g
git reset -q --hard HEAD~1; echo "  after reset to the tested commit:"; g

echo "== 9c. branch switch during the run (same SHA), then back"
git checkout -q -b fx/xg-slow9c fx/xg-dev1; git commit -q --allow-empty -m "xg slow9c"
( sleep 6; git checkout -q -b fx/xg-slow9c-other; echo "  switched during run" ) &
lci run --json > ../c9c.json; echo "  exit=$?"; wait; j ../c9c.json; echo "  on $(git branch --show-current):"; g
RID=$(python -c "import json;print(json.load(open('../c9c.json'))['result']['run_id'])")
python -c "import json;d=json.load(open('.git/lci/runs/$RID/result.json'));print('  record branch/ref:', d.get('branch'), d.get('ref'))"

echo "== 9d. dirty submodule"
git checkout -q -b fx/xg-sub fx/xg-dev1
git -c protocol.file.allow=always submodule add -q ../shal sub 2>/dev/null; git commit -qm "xg sub local only"
echo "  clean:"; g
echo x >> sub/README.md; echo "  dirty submodule:"; g
git -C sub checkout -q -- README.md
echo x > sub/newfile.txt; echo "  untracked file in submodule:"; g
rm sub/newfile.txt
git status --short
