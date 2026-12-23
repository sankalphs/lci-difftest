#!/bin/bash
# Usage: repro.sh <new folder>. The remote is a bare repository in that folder.
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; T=$PWD; export HOME=$T/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid; git config --global protocol.file.allow always
git config --global url."file://$T/o.git".insteadOf https://github.com/example/x.git
git init -q --bare -b main o.git; git init -q -b main r; cd r; cp -r "$here/.github" .
git remote add origin https://github.com/example/x.git
echo 1 > f; git add -A; git commit -qm c1; git push -q origin main
echo 2 > f; git commit -qam 'c2: on the local main, not pushed'
git switch -qc feat HEAD~1; echo 3 > g; git add -A; git commit -qm c3
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']], [f.get('tail') or f.get('error') for f in r.get('failures',[])])"; }
echo "local main: $(git log -1 --format=%s main)"
run --isolate; echo "local main: $(git log -1 --format=%s main)"
run;           echo "local main: $(git log -1 --format=%s main)"
