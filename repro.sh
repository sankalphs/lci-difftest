#!/bin/bash
# A good commit is tested, then the planted bug is committed. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm -f repro.sh
git remote add origin https://github.com/example/x.git
echo '{"rate":2}' > shared/config.json; echo '{"rate": 2}' > py/config.json; git add -A; git commit -qm good
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'parity', r['parity']['status'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])"; }
echo '== good commit'; run
cp "$here/shared/config.json" shared/; cp "$here/py/config.json" py/; git commit -qam 'rate 3'
echo '== broken commit'; run; lci status 2>/dev/null | tail -1; run --isolate
