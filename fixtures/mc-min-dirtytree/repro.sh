#!/bin/bash
# The planted bug is an uncommitted edit, docs/helper.sh is an untracked file. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" "$here/docs" "$here/core" .
git remote add origin https://github.com/example/x.git
echo true > core/test.sh; git add -A; git commit -qm good; git update-ref refs/remotes/origin/main HEAD
echo '# docs' >> docs/test.sh; git commit -qam docs
cp "$here/core/test.sh" core/test.sh; echo true > docs/helper.sh; git status --short
run() { rc=0; timeout 100 lci run --json "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json,glob; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'parity', r['parity']['status'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])
for f in sorted(glob.glob(r['log_dir'] + '/**/*', recursive=True)):
    if f.endswith('.log'): [print('  ', l.strip()) for l in open(f, errors='replace') if 'DIFF::tested' in l or 'uncommitted' in l]"; }
run; run --isolate
git commit -qam 'break core'; echo '== committed with git commit -a'; run
git stash -q -u; echo '== without the untracked file'; run; git stash pop -q
