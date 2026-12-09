#!/usr/bin/env bash
# TO: #306 probe. run --require-parity on a repo whose only step uses an unknown remote action.
# Prints exit, error.code and error.details of run --require-parity (fresh and cached).
LCI=${1:?lci path}; PY=${PY:-python3}
d=$(mktemp -d); git init -q -b main "$d/r"; cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: some-owner-xx/unknown-action@v1\n' > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
show() { "$PY" -c '
import json,sys
t=sys.stdin.read()
try:
    j=json.loads(t)
except Exception as e:
    print("  not json:", t[:300]); sys.exit()
r=j.get("result") or {}
print("  ok", j.get("ok"), "error", json.dumps(j.get("error"))[:600])
print("  parity", json.dumps(r.get("parity"))[:400], "gaps", json.dumps(r.get("gaps"))[:300])
'; }
echo "-- run --json"; "$LCI" run --json | show; echo "  exit ${PIPESTATUS[0]}"
echo "-- run --require-parity --json"; "$LCI" run --require-parity --json | show; echo "  exit ${PIPESTATUS[0]}"
echo "-- run --require-parity --no-cache --json"; "$LCI" run --require-parity --no-cache --json | show; echo "  exit ${PIPESTATUS[0]}"
cd / && rm -rf "$d"
