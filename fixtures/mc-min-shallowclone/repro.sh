#!/bin/bash
# Usage: repro.sh <new folder>. The remote is a bare repository in that folder.
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; T=$PWD; export HOME=$T/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid; git config --global protocol.file.allow always
git config --global url."file://$T/o.git".insteadOf https://github.com/example/x.git
git init -q --bare -b main o.git; git init -q -b main r; cd r; cp -r "$here/.github" .
git remote add origin https://github.com/example/x.git
for i in 1 2 3 4 5; do echo $i > f; git add -A; git commit -qm "c$i"; done; git tag -a v1.0 -m v1.0 HEAD~3
git push -q origin main v1.0; git switch -qc feat; echo 6 > g; git add -A; git commit -qm c6
state() { echo "  user's clone: shallow=$(git rev-parse --is-shallow-repository) commits=$(git rev-list --count HEAD) describe=$(git describe 2>&1)"; }
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']], [f.get('tail') or f.get('error') for f in r.get('failures',[])])"; }
state; run; state
echo '== next runs'; run --isolate; run
git log --oneline main | cat
