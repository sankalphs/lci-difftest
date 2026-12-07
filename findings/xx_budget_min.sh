#!/usr/bin/env bash
# xx: docs/agents.md says "The whole failed run stays within 4096 bytes". A failing matrix job with
# 40 legs (ASCII names) gives a run --json envelope far above 4096 bytes: result.jobs[].legs is never cut.
# Usage: bash xx_budget_min.sh [lci]
LCI=${1:-lci}
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) RO=windows-latest; PY=python;; *) RO=ubuntu-latest; PY=python3;; esac
d=$(mktemp -d)
git init -q -b main "$d/r" && cd "$d/r" || exit 1
mkdir -p .github/workflows
cat > .github/workflows/ci.yml <<EOF
on: push
jobs:
  test:
    runs-on: $RO
    strategy:
      fail-fast: false
      matrix:
        n: [$(seq -s, 1 40)]
    steps:
      - shell: bash
        run: exit 1
EOF
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
"$LCI" run --json --parallel 4 > out.json; rc=$?
$PY -c 'import json,sys;b=open(sys.argv[1],"rb").read().rstrip(b"\n");d=json.loads(b);r=d["result"];print("exit",sys.argv[2],"bytes",len(b),"failures",len(r["failures"]),"omitted",r["failures_omitted"],"jobs[].legs",sum(len(j["legs"]) for j in r["jobs"]),"bytes of result.jobs",len(json.dumps(r["jobs"],separators=(",",":"))))' out.json $rc
cd / && rm -rf "$d"
