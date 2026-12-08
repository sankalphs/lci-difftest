#!/bin/bash
# WR: lci on a conflicting PR (PR number $1, head branch $2). Prints error codes only.
n=$1; head=$2; mode=${3:-win}
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
if [ "$mode" = win ]; then w="$TEMP/wr-conflict"; else w="$HOME/difftest-work-wr/wr-conflict"; fi
rm -rf "$w"; git clone -q --branch "$head" https://github.com/sankalphs/lci-difftest.git "$w" || exit 1
cd "$w" || exit 1
git fetch -q origin "refs/pull/$n/head" 2>/dev/null
echo "pull merge ref: $(git ls-remote origin "refs/pull/$n/merge" | wc -l)"
short() { python -c 'import json,sys
d=json.load(sys.stdin); e=d.get("error") or {}; r=d.get("result") or {}
print("ok=%s code=%s msg=%s jobs=%s" % (d.get("ok"), e.get("code"), (e.get("message") or "")[:160], [(j.get("key"), j.get("status"), j.get("reason")) for j in r.get("jobs", [])]))'; }
if [ "$mode" = win ]; then
  echo "plan --pr:";            lci plan --pr "$n" --json | short
  echo "run --pr --isolate:";   lci run --pr "$n" --isolate --json --parallel 1 --no-cache | short
  echo "run --pr (shared):";    lci run --pr "$n" --json --parallel 1 --no-cache | short
fi
if [ -f "$EVF" ]; then
  echo "run --event-file --isolate:"; lci run --event-file "$EVF" --isolate --json --parallel 1 --no-cache | short
  echo "run --event-file:";           lci run --event-file "$EVF" --json --parallel 1 --no-cache | short
fi
echo "plan --event pull_request (plain):"; lci plan --event pull_request --json | short
