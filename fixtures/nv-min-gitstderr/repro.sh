#!/bin/bash
# The commit is good, the uncommitted edit is broken. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/.github" .
echo 'add() { echo $(($1 + $2)); }' > calc.sh; git add -A; git commit -qm good
cp "$here/calc.sh" calc.sh    # the edit that GitHub fails when it is pushed
run() { rc=0; timeout 100 lci run --isolate --no-cache > ../log 2>&1 || rc=$?; echo "$1: exit $rc"; }
run 'plain'                                                  # exit 1 (right)
git config --global core.fsyncObjectFiles true
run 'core.fsyncObjectFiles=true in ~/.gitconfig'             # exit 0 (false green)
git config --global --unset core.fsyncObjectFiles 2>/dev/null
GIT_TRACE=1 run 'GIT_TRACE=1'                                # exit 0 (false green)
