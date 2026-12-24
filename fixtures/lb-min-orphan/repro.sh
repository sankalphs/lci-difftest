#!/bin/bash
# Usage: repro.sh [KILL|HUP|TERM] [lci run flags]   in a new clone of fx/lb-min-orphan
# The first run tests a good commit with a slow build and is stopped in its build step.
# The second run tests the published commit (price 0): red on GitHub.
set -u
sig=${1:-KILL}; shift
git config user.name dev; git config user.email dev@example.invalid
bad=$(git rev-parse HEAD)
echo 100 > price.txt; echo 6 > secs.txt; git commit -qam good
lci run --json --no-cache "$@" > /dev/null 2>&1 &
p=$!
sleep 2; kill "-$sig" "$p"; wait "$p"; echo "first run: exit $?"
git reset -q --hard "$bad"
lci run --json --no-cache "$@" > run2.json; echo "second run: exit $?"; rm run2.json
lci logs build
lci status --local
