#!/bin/bash
# Commit 1 is clean. Commit 2 changes only .ruby-version and go/HEADER, so both linters must fail. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm repro.sh
git remote add origin https://github.com/example/x.git
echo 2.7 > .ruby-version; echo 'Copyright 2026 Example' > go/HEADER; rm go/new.go; git add -A; git commit -qm good
run() { rc=0; timeout 110 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'parity', r['parity']['status'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])"; }
echo '== commit 1'; run --isolate; run --hosted
cp "$here/.ruby-version" .; cp "$here/go/HEADER" go/; git commit -qam 'new Ruby version, new licence header'
echo '== commit 2'; run --isolate; run --hosted
export HOME=$PWD/../home2; cp -r ../home "$HOME"; rm -r "$HOME/.cache/rubocop_cache" "$HOME/.cache/golangci-lint"
echo '== commit 2, without the caches of the two linters in HOME'; run --isolate
