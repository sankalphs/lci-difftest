#!/bin/bash
# Usage: repro.sh <new folder>. The home folder has a node_modules.
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm repro.sh; git add -A; git commit -qm x
git remote add origin https://github.com/example/x.git
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json,glob; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']], *[l.strip()[6:] for f in sorted(glob.glob(r['log_dir'] + '/**/*.log', recursive=True)) for l in open(f, errors='replace') if l.startswith('DIFF::')])"; }
echo '== new home folder'; run --hosted
export HOME=$PWD/../home2; mkdir "$HOME"; cp ../home/.gitconfig "$HOME"
(cd "$HOME" && npm i --no-audit --no-fund ms@2.1.3 > /dev/null)
echo '== home folder of a developer'; run --hosted; run --isolate; run
