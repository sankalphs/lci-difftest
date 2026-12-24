#!/bin/bash
# Usage: repro.sh <new folder>. The developer has ~/.config/git/ignore and ~/flyway.conf.
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
export JAVA_TOOL_OPTIONS="${JAVA_TOOL_OPTIONS:-} -Duser.home=$HOME"      # Java takes the home folder from the user database
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm repro.sh; git add -A; git commit -qm x
git remote add origin https://github.com/example/x.git
run() { rc=0; timeout 100 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])"; ls "$HOME"/*.db 2>/dev/null || true; }
echo '== empty home folder'; run --isolate
mkdir -p ~/.config/git; echo 'scripts/' > ~/.config/git/ignore
printf 'flyway.url=jdbc:h2:%s/dev\nflyway.user=sa\nflyway.password=\n' "$HOME" > ~/flyway.conf
echo '== home folder of a developer'; run --isolate; run --hosted
