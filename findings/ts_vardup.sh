#!/bin/bash
# TS: #611 duplicate-case vars check. Scratch repo outside any work tree; .lci.yml vars {UZ_D: one, uz_d: two}.
# Usage: ts_vardup.sh <scratch-dir>   (LCI = lci binary; private LCI_STATE_DIR set by the caller)
B="$1"
rm -rf "$B"; mkdir -p "$B/.github/workflows"; cd "$B" || exit 1
git init -q -b main . || exit 1
printf 'vars:\n  UZ_D: one\n  uz_d: two\n' > .lci.yml
cat > .github/workflows/v.yml <<'EOF'
on: push
jobs:
  v:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::d=${{ vars.UZ_D }}"
EOF
git -c user.name=t -c user.email=t@example.invalid add -A
git -c user.name=t -c user.email=t@example.invalid commit -qm v
for i in 1 2 3; do
  "$LCI" run --json --no-cache --os-policy all --parallel 1 > "$B.out.json" 2>/dev/null
  rc=$?
  echo "exit $rc $("${PY:-python3}" -c 'import json,sys;d=json.load(open(sys.argv[1]));e=d.get("error") or {};print(e.get("code"),"|",(e.get("message") or "")[:200])' "$B.out.json")"
  grep -rh "DIFF::d=" "$LCI_STATE_DIR"/runs/*/v.yml 2>/dev/null | tail -1
done
cd / && rm -rf "$B" "$B.out.json"
