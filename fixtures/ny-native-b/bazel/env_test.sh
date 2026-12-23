#!/bin/sh
# the test must not see variables of the runner
test -z "$GITHUB_SHA" || { echo leaked; exit 1; }
echo "tmp=$(test -d "$TEST_TMPDIR" && test -w "$TEST_TMPDIR" && echo ok) wd=$(basename "$PWD")"
