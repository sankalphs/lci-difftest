#!/bin/bash
# Two pushed good commits, then an uncommitted edit in py/. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" "$here/js" .
git remote add origin https://github.com/example/x.git
mkdir py; echo ok > py/a; git add -A; git commit -qm good; git update-ref refs/remotes/origin/main HEAD
echo x > README; git add -A; git commit -qm docs
run() { rc=0; timeout 100 lci run --json "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'parity', r['parity']['status'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])"; }
cp "$here/py/a" py/a                  # the edit that GitHub fails when it is pushed
run --no-cache; run --no-cache --isolate     # exit 0, py.yml did not run
git commit -qam edit; run --no-cache  # exit 1
