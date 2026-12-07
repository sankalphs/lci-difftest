#!/usr/bin/env bash
# xg push-gate cases on a Linux host (WSL). Run: bash xg_wsl_cases.sh <scratch-dir>
# Needs: lci on PATH, gh (a wrapper for gh.exe is fine), push access to sankalphs/lci-difftest.
# Every branch is fx/xg-*l; delete them afterwards (see the end of findings/xg.md).
set -u
W=${1:?scratch dir}
FX=/mnt/d/Coding/lci-difftest/fixtures/xg-gate
SCR=/mnt/d/Coding/lci-difftest/findings
mkdir -p "$W" && cd "$W" || exit 1
rm -rf xgl
git clone -q https://github.com/sankalphs/lci-difftest.git xgl && cd xgl || exit 1
git config credential.helper "!'/mnt/c/Program Files/GitHub CLI/gh.exe' auth git-credential"
git config user.name xg; git config user.email xg@example.invalid
j() { python3 -c "
import json,sys;d=json.load(open(sys.argv[1]));r=d.get('result') or {}
e=d.get('error');print('  error:', e and (e['code'], e['message'][:150]))
run=r.get('run') or (r if 'summary' in r and 'sha' in r else None)
print('  run:', run and (run['sha'][:12], run['ok'], run.get('workspace'), 'passed', run['summary']['jobs_passed'], 'cached', run['summary']['legs_cached']))
print('  push:', r.get('push') and r['push']['args'])
p=r.get('post') or (r if 'statuses' in r else None)
print('  post:', p and (p['sha'], [(s['context'],s['state'],s['description'],s['action']) for s in p['statuses']]))" "$1"; }
log() { echo "$1 $(git rev-parse HEAD)" >> ../shas.txt; }
: > ../shas.txt

echo "== setup: base"
git checkout -q --orphan fx/xg-lbase && git rm -rqf . && cp -r "$FX"/. . && printf 'ok\n' > state.txt
git add -A && git commit -qm "xg linux base: passing" && log base
lci push --json > ../base.json; echo "  exit=$?"; j ../base.json

echo "== A: --event workflow_dispatch on a commit whose push ci fails"
git checkout -q -b fx/xg-ev2 fx/xg-lbase && printf 'bad\n' > state.txt && git commit -qam "xg A linux: ci fails" && log A
lci push --json --event workflow_dispatch > ../A.json; echo "  exit=$?"; j ../A.json

echo "== B: push HEAD to fx/xg-prod2 (prod.yml runs there) from branch fx/xg-dev2"
git checkout -q -b fx/xg-dev2 fx/xg-lbase && git commit -q --allow-empty -m "xg B linux" && log B
lci push --json -- origin HEAD:refs/heads/fx/xg-prod2 > ../B.json; echo "  exit=$?"; j ../B.json

echo "== C: skip_jobs in a git-excluded .lci.yml"
git checkout -q -b fx/xg-cfg2 fx/xg-ev2 && git commit -q --allow-empty -m "xg C linux: ci fails" && log C
echo .lci.yml >> .git/info/exclude; printf 'skip_jobs: [ci.yml/check]\n' > .lci.yml
echo "  status: [$(git status --porcelain)]"
lci push --json > ../C.json; echo "  exit=$?"; j ../C.json
rm .lci.yml

echo "== D: skip-worktree + deleted blocker.txt, shared run, git push, post"
git checkout -q -b fx/xg-sw2 fx/xg-lbase && echo blocked > blocker.txt && git add blocker.txt && git commit -qm "xg D linux: blocker committed" && log D
git update-index --skip-worktree blocker.txt && rm blocker.txt
echo "  status: [$(git status --porcelain)]"
lci run --json > ../D-run.json; echo "  run exit=$?"; j ../D-run.json
git push -q -u origin fx/xg-sw2 2>/dev/null
lci post --json > ../D-post.json; echo "  post exit=$?"; j ../D-post.json
git update-index --no-skip-worktree blocker.txt && git checkout -q -- blocker.txt

echo "== E: state.txt edited and restored during lci push (isolated)"
git checkout -q -b fx/xg-slow3 fx/xg-lbase && printf 'bad\n' > state.txt && git commit -qam "xg E linux: state bad" && log E
( bash "$SCR/xg_writer.sh" 5 14 ) &
lci push --json > ../E.json; echo "  exit=$?"; wait; j ../E.json
echo "  rerun --isolate (cache):"; lci run --json --isolate > ../E2.json; j ../E2.json
echo "  rerun --isolate --no-cache:"; lci run --json --isolate --no-cache > ../E3.json; j ../E3.json

echo "== F: refspec source branch moves during the run"
git checkout -q -b fx/xg-slow4 fx/xg-lbase && git commit -q --allow-empty -m "xg F linux: S" && log F
bash "$SCR/xg_moveref.sh" fx/xg-slow4-tgt 6

echo "== G: accept_skips in a git-excluded .lci.yml"
git checkout -q -b fx/xg-acc2 fx/xg-lbase
printf 'name: windows\non: push\njobs:\n  win:\n    runs-on: windows-latest\n    steps:\n      - shell: bash\n        run: |\n          echo "DIFF::os=$RUNNER_OS"\n          if [ "$RUNNER_OS" = Windows ]; then echo "fails on Windows"; exit 1; fi\n' > .github/workflows/windows.yml
git add .github/workflows/windows.yml && git commit -qm "xg G linux: windows-only job fails on Windows" && log G
printf 'accept_skips: ["runs-on:windows-latest"]\n' > .lci.yml
echo "  status: [$(git status --porcelain)]"
lci push --json > ../G.json; echo "  exit=$?"; j ../G.json
rm .lci.yml
echo "== shas"; cat ../shas.txt
