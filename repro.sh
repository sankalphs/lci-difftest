#!/bin/bash
# The test passes for 4 seconds, then it fails. Usage: repro.sh <new folder> [run flags]
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; shift; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" .; git remote add origin https://github.com/example/x.git
end=$(($(date +%s) + 4)); echo $end > expires; git add -A; git commit -qm 1
run() { rc=0; timeout 100 lci run --json "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log')).get('result') or {}; print('run $*:', 'exit $rc', [(j['key'], j['status'], [l.get('reason') for l in j['legs']]) for j in r.get('jobs', [])])"; }
run "$@"                      # passes, goes into the leg cache
while [ $(date +%s) -le $end ]; do sleep 1; done
run "$@" --no-cache           # fails, as on GitHub
lci status 2>/dev/null | tail -2
run "$@" --failed             # success:cached: the failed job did not run
run "$@"                      # the same
lci status 2>/dev/null | tail -2
