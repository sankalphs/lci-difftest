#!/usr/bin/env bash
# xx: a step whose shell cannot be resolved (LCI_BASH -> missing file: env.bash_override_missing) fails
# with failures[].code "" and fix "", the code only inside the error text. agents.md: a failure with a
# non-empty code did not fail in your code; apply its fix.
# Usage: bash xx_bash_override.sh [lci]
LCI=${1:-lci}
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) RO=windows-latest; PY=python;; *) RO=ubuntu-latest; PY=python3;; esac
d=$(mktemp -d)
git init -q -b main "$d/r" && cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: %s\n    steps:\n      - shell: bash\n        run: echo ok\n' "$RO" > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
LCI_BASH="$d/nope/bash.exe" "$LCI" run --json > out.json; rc=$?
$PY -c 'import json,sys;d=json.load(open(sys.argv[1]));f=d["result"]["failures"][0];print("exit",sys.argv[2],"error.code",d["error"]["code"],"| failure:",json.dumps({k:f[k] for k in ("code","fix","exit_code","error")}))' out.json $rc
cd / && rm -rf "$d"
