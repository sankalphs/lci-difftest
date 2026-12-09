#!/bin/bash
# TO (WSL): #380 symlinked cwd, #381 double quote in clone path, #382 dubious ownership, with the lci MAIN build.
# Copies of yq_1_linkroot.sh, yq_2_nodequote.sh, yq_3_owner.sh with /var/tmp dirs (not ~) and private lci state.
# Usage: bash findings/to_yq.sh [lci]   (default /tmp/to-bin/lci; pass ~/.local/bin/lci for the 5b2d0a9 base)
set -u
LCI=${1:-/tmp/to-bin/lci}
[ -x /tmp/to-bin/lci ] || { mkdir -p /tmp/to-bin && cp /mnt/c/Users/*/AppData/Local/Temp/to-bin/lci-linux /tmp/to-bin/lci && chmod +x /tmp/to-bin/lci; }
export PATH="/usr/local/bin:/usr/bin:/bin"
S=/var/tmp/to-state/yq
export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=/var/tmp/to-state/tools LCI_ACTIONS_DIR=$S/actions TMPDIR=/var/tmp
mkdir -p $LCI_STATE_DIR $LCI_ACTIONS_DIR $LCI_TOOL_CACHE
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
"$LCI" version
clone() { git clone -q --branch "$1" https://github.com/sankalphs/lci-difftest.git "$2"; git -C "$2" branch --unset-upstream 2>/dev/null; git -C "$2" update-ref -d "refs/remotes/origin/$1"; }

echo "##### #380 symlinked cwd"
base=/var/tmp/to-yq-lr; rm -rf "$base"; mkdir -p "$base"
clone fx/yq-min-linkroot "$base/target"; ln -s target "$base/link"
for d in "$base/target" "$base/link"; do
  cd "$d" || exit 1
  o=$("$LCI" run --json --os-policy strict --no-cache)
  ld=$(printf '%s' "$o" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["result"]["log_dir"])')
  echo "== cwd $d ok=$(printf '%s' "$o" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["ok"], [w[:150] for w in d["result"].get("warnings") or []])')"
  grep -rh '^DIFF::' "$ld" | sed 's/^/   /'
done
cd /; rm -rf "$base"

echo "##### #381 double quote in path"
base=/var/tmp/to-yq-nq; rm -rf "$base"; mkdir -p "$base"
for leaf in plain 'q"x'; do
  d="$base/$leaf"; clone fx/yq-paths "$d"; cd "$d" || exit 1
  ld=$("$LCI" run --json --os-policy strict --no-cache --workflow main.yml --job paths | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["log_dir"])')
  echo "== $d"
  grep -rh -A3 'nodeact: running with node\|^DIFF::node_\|Cannot find module' "$ld" | grep -v '^--$' | sed 's/^/   /' | head -12
done
cd /; rm -rf "$base"

echo "##### #382 dubious ownership"
base=/var/tmp/to-yq-owner; rm -rf "$base"; mkdir -p "$base"
clone fx/yq-min-owner "$base/r"; cd "$base/r" || exit 1
show() {
  python3 -c '
import json, os, sys
d = json.load(sys.stdin)
r = d.get("result") or {}
print("  ok", d.get("ok"), "error", json.dumps(d.get("error"))[:400])
if "git" in r: print("  git", json.dumps(r["git"])[:300])
for j in r.get("jobs", []): print("  job", j.get("key") or j.get("name"), j.get("status"), j.get("reason", ""))
'
}
for mode in normal owner; do
  if [ $mode = owner ]; then export GIT_TEST_ASSUME_DIFFERENT_OWNER=1; fi
  echo "=== $mode: git rev-parse HEAD"; git rev-parse HEAD 2>&1 | head -2
  echo "=== $mode: lci plan"; "$LCI" plan --json | show
  echo "=== $mode: lci run"; "$LCI" run --json --os-policy strict --no-cache | show
  echo "=== $mode: lci run --isolate"; "$LCI" run --json --os-policy strict --no-cache --isolate | show
  echo "=== $mode: lci status"; "$LCI" status --json | show
done
unset GIT_TEST_ASSUME_DIFFERENT_OWNER
cd /; rm -rf "$base"
echo "##### done"
