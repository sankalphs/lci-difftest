#!/bin/bash
# State A, then the commit of this fixture (state B), with the cache kept between the runs. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm repro.sh; sh state-a.sh; git add -A; git commit -qm A
git remote add origin https://github.com/example/x.git
run() { rc=0; timeout 115 lci run --json --no-cache --isolate "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json,glob; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']], *[l.strip()[6:] for f in sorted(glob.glob(r['log_dir'] + '/**/*.log', recursive=True)) for l in open(f, errors='replace') if l.startswith('DIFF::')])"; }
echo '== A'; run --actions-cache persist
cp "$here/src/b.js" src/; cp "$here/pkg/core.py" pkg/; rm pkg/__init__.py; git add -A; git commit -qm B
echo '== B'; run --actions-cache persist; echo '== B without a cache'; run
