#!/usr/bin/env bash
# TO: does one refused workflow stop the other workflows of an lci run?
# Case "schema": bad.yml has an unknown step key (load error). Case "callin": main.yml calls callee.yml without its
# required input r (that has a default), refused since c81b6b3e (#317). good.yml is valid in both cases.
# Usage: PY=python bash to_inv.sh <lci> <case> <dir>   (dir outside any git work tree; removed at the end)
LCI=$1; CASE=$2; d=$3
rm -rf "$d"; mkdir -p "$d/.github/workflows" && cd "$d" || exit 1
git init -q -b main .
printf 'on: push\njobs:\n  ok:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo DIFF::good=ran\n' > .github/workflows/good.yml
if [ "$CASE" = schema ]; then
  printf 'on: push\njobs:\n  bad:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n        bogus: 1\n' > .github/workflows/bad.yml
else
  printf 'on:\n  workflow_call:\n    inputs:\n      r: {type: string, required: true, default: rd}\njobs:\n  show:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo r=${{ inputs.r }}\n' > .github/workflows/callee.yml
  printf 'on: push\njobs:\n  call:\n    uses: ./.github/workflows/callee.yml\n' > .github/workflows/main.yml
fi
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm i
"$LCI" run --json --parallel 1 --os-policy host --no-cache > out.json; rc=$?
${PY:-python3} -c '
import json, sys
d = json.load(open("out.json"))
r = d.get("result") or {}
e = d.get("error") or {}
print("exit", sys.argv[1], "ok", d.get("ok"), "code", e.get("code"), "msg", (e.get("message") or "")[:160])
print("jobs", [(j.get("name") or j.get("id"), j.get("status")) for j in r.get("jobs", [])])
print("warnings", [str(w)[:200] for w in (r.get("warnings") or [])])
' "$rc"
cd / && rm -rf "$d"
