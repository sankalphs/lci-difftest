#!/bin/bash
# YQ finding 3 (Linux): a local node action fails when the clone path has a double quote.
# lci passes the script as one raw argument string "<path>" and SplitArgs drops the inner quotes.
# Usage (WSL/Linux): bash findings/yq_2_nodequote.sh
set -u
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
base="$HOME/yq-nq"
rm -rf "$base"; mkdir -p "$base"
for leaf in plain 'q"x'; do
  d="$base/$leaf"
  git -c http.postBuffer=1048576 clone -q --branch fx/yq-paths https://github.com/sankalphs/lci-difftest.git "$d"
  git -C "$d" branch --unset-upstream 2>/dev/null
  git -C "$d" update-ref -d refs/remotes/origin/fx/yq-paths
  cd "$d" || exit 1
  ld=$(lci run --json --os-policy strict --no-cache --workflow main.yml --job paths | python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["log_dir"])')
  echo "== $d"
  grep -rh -A3 'nodeact: running with node\|^DIFF::node_' "$ld" | grep -v '^--$' | sed 's/^/   /' | head -12
done
rm -rf "$base"
