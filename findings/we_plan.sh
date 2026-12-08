#!/bin/sh
# we: lci plan --json at skip-marker heads (fx/we-sk). Usage: sh we_plan.sh <workdir>
# Prints one line per case: case filter status.
set -u
W="$1"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
rm -rf "$W"
git clone -q https://github.com/sankalphs/lci-difftest "$W" || exit 1
cd "$W" || exit 1
git fetch -q origin 'refs/tags/we-sk-*:refs/tags/we-sk-*'
PY=${PY:-python3}
show() {
  $PY -c "
import json,sys
d=json.load(sys.stdin); r=d.get('result') or {}
print(sys.argv[1], d.get('ok'), [(w.get('filter'), w.get('status')) for w in r.get('workflows', [])])" "$1"
}
# ff cases: branch fx/we-sk at <sha>, origin/fx/we-sk at its first parent
for c in t_skipci:3c1bdc1007c76a5287a12dec4694467db28b77b2 b_noci:03f7fca2df k_2blank:6547d2db58 n_head:b0475e16d9 m_mergehead:786132fe7d; do
  id=${c%%:*}; sha=$(git rev-parse "${c#*:}")
  git checkout -q -f -B fx/we-sk "$sha"
  git update-ref refs/remotes/origin/fx/we-sk "$sha^1"
  lci plan --json | show "$id"
done
# new branch fx/we-sk-new1 (no origin ref of that name)
git checkout -q -f -B fx/we-sk-new1 93fdec6061
git update-ref -d refs/remotes/origin/fx/we-sk-new1 2>/dev/null
lci plan --json | show new_skip
# tag
git checkout -q -f --detach we-sk-t1
lci plan --json --tag we-sk-t1 | show tag_skip
