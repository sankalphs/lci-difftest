#!/bin/bash
# The tested commit is already pushed (origin/main == HEAD). Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" "$here/docs" "$here/core" .
git remote add origin https://github.com/example/x.git
echo true > core/test.sh; git add -A; git commit -qm good; git update-ref -m push refs/remotes/origin/main HEAD
cp "$here/core/test.sh" core/test.sh; git commit -qam 'break core'
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json,glob; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])
for f in sorted(glob.glob(r['log_dir'] + '/**/*', recursive=True)):
    if f.endswith('.log'): [print('  ', l.strip()) for l in open(f, errors='replace') if 'DIFF::' in l]"; }
echo '== before the push'; run
git update-ref -m 'update by push' refs/remotes/origin/main HEAD
echo '== after git push'; run
echo '== rerun of the first run (GitHub: a rerun keeps the event)'; run --rerun last
run --isolate
lci status 2>/dev/null | tail -1
