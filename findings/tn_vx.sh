#!/bin/bash
# UO: local repro of #543 (pull_request types: []/~) and #544 (upstream with another name) with lci main.
# Usage: uo_vx.sh <scratch_dir> <fixtures_dir> <out_prefix>   (LCI = lci binary; LCI_* dirs set by the caller)
# No GitHub push: origin is a local bare repo. Writes <out_prefix>-543-*.json and <out_prefix>-544-*.json.
set -u
S="$1"; FX="$2"; OUT="$3"
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
rm -rf "$S"; mkdir -p "$S"
"$LCI" version > "$OUT-version.txt"

# --- #543: pull_request types: [] / ~
git init -q --bare "$S/pr-origin.git"
git init -q -b fx/vx-min-prtypes1-base "$S/pr"
cd "$S/pr" || exit 1
git remote add origin "$S/pr-origin.git"
cp -r "$FX/vx-min-prtypes/base/." .
git add -A; git commit -q -m base
git push -q origin fx/vx-min-prtypes1-base
git checkout -q -b fx/vx-min-prtypes1
cp -r "$FX/vx-min-prtypes/head/." .
git add -A; git commit -q -m head
git push -q -u origin fx/vx-min-prtypes1
"$LCI" plan --json --event pull_request --base fx/vx-min-prtypes1-base > "$OUT-543-plan.json" 2> "$OUT-543-plan.err" \
  || "$LCI" plan --json --event pull_request > "$OUT-543-plan.json" 2> "$OUT-543-plan.err"
"$LCI" run --json --event pull_request --parallel 1 --no-cache --os-policy strict > "$OUT-543-run.json" 2> "$OUT-543-run.err"
echo "543 exit=$?"

# --- #544: upstream with another name (scenario upm1: push of the merge only, before = C1)
git init -q --bare "$S/up-origin.git"
git init -q -b fx/vx-upm9-base "$S/up"
cd "$S/up" || exit 1
git remote add origin "$S/up-origin.git"
cp -r "$FX/vx-min-upstream/." .
git add -A; git commit -q -m B0
git push -q origin fx/vx-upm9-base
git checkout -q -b fx/vx-upm9 origin/fx/vx-upm9-base
echo c1 >> a/a.txt; git commit -q -am C1
git push -q origin fx/vx-upm9
git checkout -q fx/vx-upm9-base
echo x >> c/c.txt; git commit -q -am X
git push -q origin fx/vx-upm9-base
git checkout -q fx/vx-upm9
git merge -q --no-ff -m M origin/fx/vx-upm9-base
echo "544 upstream=$(git rev-parse --abbrev-ref '@{u}')"
"$LCI" plan --json > "$OUT-544-plan.json" 2> "$OUT-544-plan.err"
git branch -q --set-upstream-to=origin/fx/vx-upm9
"$LCI" plan --json > "$OUT-544-ctl.json" 2> "$OUT-544-ctl.err"
echo "544 done"
