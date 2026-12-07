#!/bin/bash
# YQ finding 1 (Linux): lci run from a path through a symlink to the clone.
# Usage (WSL/Linux): bash findings/yq_1_linkroot.sh
set -u
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
base="$HOME/yq-lr"
rm -rf "$base"; mkdir -p "$base"
git -c http.postBuffer=1048576 clone -q --branch fx/yq-min-linkroot https://github.com/sankalphs/lci-difftest.git "$base/target"
git -C "$base/target" branch --unset-upstream 2>/dev/null
git -C "$base/target" update-ref -d refs/remotes/origin/fx/yq-min-linkroot
ln -s target "$base/link"
for d in "$base/target" "$base/link"; do
  cd "$d" || exit 1
  ld=$(lci run --json --os-policy strict --no-cache | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d["result"]["log_dir"])')
  echo "== cwd $d  log_dir=$ld"
  grep -rh '^DIFF::' "$ld" | sed 's/^/   /'
done
