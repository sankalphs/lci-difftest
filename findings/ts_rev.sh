#!/bin/bash
# TS: run ta-min-rev without revwf.yml (#612 action refs). Env: LCI, base dir as $1.
# Uses a fresh LCI_STATE_DIR under the base dir; prints the result and the DIFF:: markers.
B="$1"; rm -rf "$B"; mkdir -p "$B/state"
export LCI_STATE_DIR="$B/state"
git clone -q --branch fx/ta-min-rev --single-branch https://github.com/sankalphs/lci-difftest.git "$B/w" || exit 1
cd "$B/w" || exit 1
git rm -q .github/workflows/revwf.yml && GIT_AUTHOR_NAME=ts GIT_AUTHOR_EMAIL=ts@x.invalid GIT_COMMITTER_NAME=ts GIT_COMMITTER_EMAIL=ts@x.invalid git commit -qm "ts: no revwf" || exit 1
"$LCI" run --json --os-policy strict --parallel 1 --workflow rev,revcommit,revshim > "$B/r.json" 2> "$B/err.txt"
echo "exit $?"
${PY:-python3} -c "
import json,sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
e=d.get('error') or {}; print('ok',d.get('ok'),'err',e.get('code'),e.get('message'))
for f in (d.get('result') or {}).get('failures') or []: print('FAIL',f.get('job'),f.get('step'))
" "$B/r.json"
grep -rh "DIFF::" "$B/state/runs" 2>/dev/null | grep -v "echo" | sed 's/^.*DIFF::/DIFF::/' | sort -u
cd / && rm -rf "$B"
