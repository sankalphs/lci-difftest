#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../infra/stacks"
if [ "$BEFORE" = 0000000000000000000000000000000000000000 ] || ! git cat-file -e "$BEFORE" 2>/dev/null; then
  list=$(ls -d */ | tr -d /)
else
  list=$(git diff --name-only "$BEFORE" HEAD -- . | cut -d/ -f3 | sort -u)
fi
echo "stacks=$(jq -Rnc '[inputs|select(length>0)]' <<< "$list")"
echo "any=$([ -n "$list" ] && echo true || echo false)"
echo "count=$(wc -w <<< "$list")"
