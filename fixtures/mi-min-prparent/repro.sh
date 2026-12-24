#!/bin/bash
# Branch feat: commit 1 breaks core, commit 2 changes docs. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" "$here/docs" "$here/core" .
git remote add origin https://github.com/example/x.git
echo true > core/test.sh; git add -A; git commit -qm base; git update-ref refs/remotes/origin/main HEAD
git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/main; git switch -qc feat
cp "$here/core/test.sh" core/test.sh; git commit -qam 'break core'
echo '# docs' >> docs/test.sh; git commit -qam docs
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json,glob; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'parity', r['parity']['status'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])
for f in sorted(glob.glob(r['log_dir'] + '/**/*', recursive=True)):
    if f.endswith('.log'): [print('  ', l.strip()) for l in open(f, errors='replace') if l.startswith('DIFF::')]"; }
run --event pull_request; run --event pull_request --isolate
git switch -q --detach main; git merge -q --no-ff -m 'Merge feat into main' feat; git switch -qc merged
echo '== HEAD is the merge commit, as on GitHub'; run --event pull_request --isolate
