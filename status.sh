#!/bin/sh
echo "STABLE_SUBJECT $(git log -1 --format=%s)"
echo "STABLE_DIRTY $(git status --porcelain | grep -c .)"
echo "STABLE_CI ${GITHUB_ACTIONS:-no}-${CI:-no}"
