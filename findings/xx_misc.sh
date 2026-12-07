#!/usr/bin/env bash
# xx: Linux checks of two more contract rules.
# ADR 0003: "A result that lci cannot write to stdout ... lci prints `lci: write result: <error>` on stderr
# and exits 10." cli-contract: 130 interrupted, run.interrupted.
# Usage: bash xx_misc.sh [lci]   (Linux; needs /dev/full and timeout)
LCI=${1:-lci}
d=$(mktemp -d)
git init -q -b main "$d/r"
cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: sleep 30\n' > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
"$LCI" version --json > /dev/full 2> err.txt; echo "version --json > /dev/full -> exit $? stderr=[$(cat err.txt)]"
"$LCI" plan --json > /dev/full 2> err.txt; echo "plan --json > /dev/full -> exit $? stderr=[$(cat err.txt)]"
timeout --preserve-status -s INT 3 "$LCI" run --json > out.json 2> err.txt; rc=$?
echo "run --json, SIGINT after 3 s -> exit $rc error=[$(grep -o "\"error\":{\"code.*" out.json | head -c 300)] stderr=[$(head -c 200 err.txt)]"
cd / && rm -rf "$d"
