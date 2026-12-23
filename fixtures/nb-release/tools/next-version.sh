#!/bin/bash
# Conventional commits since the tag give the bump.
set -euo pipefail
last=$1; v=${last#v}; IFS=. read -r ma mi pa <<< "$v"
log=$(git log --format='%s%n%b' "$last..HEAD")
if grep -qE '^(BREAKING CHANGE|[a-z]+(\(.*\))?!:)' <<< "$log"; then b=major
elif grep -qE '^feat' <<< "$log"; then b=minor
elif [ -n "$log" ]; then b=patch
else b=none; fi
case $b in major) ma=$((ma+1)); mi=0; pa=0;; minor) mi=$((mi+1)); pa=0;; patch) pa=$((pa+1));; esac
echo "version=$ma.$mi.$pa"; echo "bump=$b"
