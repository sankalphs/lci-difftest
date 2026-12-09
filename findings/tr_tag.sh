#!/bin/bash
# TR: local-only repro of #271 (--tag payload base_ref / compare / commits) for three tag placements.
# Usage: tr_tag.sh <work-dir> <lci-binary> [extra lci args]   (Git Bash on Windows, or bash in WSL). Never pushes.
# origin = https://github.com/sankalphs/lci-difftest (URL only, never fetched); refs/remotes/origin/fx/xq-min-tagtip = H.
#   tip   = H (head of origin/fx/xq-min-tagtip)       GitHub: base_ref refs/heads/fx/xq-min-tagtip, compare .../compare/<tag>, commits []
#   mid   = P (parent of H)                           GitHub: base_ref null, compare .../compare/<tag>, commits []
#   fresh = F (child of H, on no branch)              GitHub: base_ref null, compare .../commit/<sha12>, commits [F]
set -u
W=$1; LCI=$2; shift 2
FX=$(cd "$(dirname "$0")/../fixtures/xq-min-tagtip" && pwd) || exit 1
rm -rf "$W"; mkdir -p "$W" || exit 1
cd "$W" || exit 1
export GIT_AUTHOR_NAME=tr GIT_AUTHOR_EMAIL=tr@example.invalid GIT_COMMITTER_NAME=tr GIT_COMMITTER_EMAIL=tr@example.invalid
git init -q -b fx/xq-min-tagtip c && cd c || exit 1
git config core.autocrlf false
cp -r "$FX"/. .
git add -A && git commit -qm "P: fixture" || exit 1
P=$(git rev-parse HEAD)
echo h > h.txt && git add h.txt && git commit -qm "H: head" || exit 1
H=$(git rev-parse HEAD)
git remote add origin https://github.com/sankalphs/lci-difftest.git
git update-ref refs/remotes/origin/fx/xq-min-tagtip "$H"
git branch -q --set-upstream-to=origin/fx/xq-min-tagtip 2>/dev/null
echo f > f.txt && git add f.txt && F=$(git commit-tree "$(git write-tree)" -p "$H" -m "F: fresh") && git reset -q --hard "$H" && rm -f f.txt
git tag xq-tip-1 "$H"; git tag xq-mid-1 "$P"; git tag xq-fresh-1 "$F"
echo "P=${P:0:12} H=${H:0:12} F=${F:0:12}"
"$LCI" version
for t in xq-tip-1 xq-mid-1 xq-fresh-1; do
  git checkout -q --detach "refs/tags/$t" && git clean -fdxq
  out=$("$LCI" run --json --tag "$t" --no-cache --parallel 1 "$@" 2>/dev/null)
  ld=$(printf '%s' "$out" | python3 -c 'import json,sys; j=json.load(sys.stdin); print((j.get("result") or {}).get("log_dir",""))' 2>/dev/null \
       || printf '%s' "$out" | python -c 'import json,sys; j=json.load(sys.stdin); print((j.get("result") or {}).get("log_dir",""))')
  echo "== $t sha=$(git rev-parse --short=12 HEAD) log_dir=${ld:+set}"
  [ -n "$ld" ] && grep -rhoE 'DIFF::[A-Za-z0-9_]+=.*' "$ld" | tr -d '\r' | sort -u
  printf '%s' "$out" | grep -oE '"(id|status|reason)": *"[^"]*"' | tr '\n' ' ' | cut -c1-600; echo
done
