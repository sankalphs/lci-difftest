#!/usr/bin/env bash
# TO: print the step logs of the newest WSL run of fixture $1 whose log path matches $2 (grep pattern on file text).
fx=$1; pat=$2
for f in $(ls -t /var/tmp/to-state/state/runs/*/result.json); do
  if grep -q "fx/$fx\"" "$f"; then
    d=$(dirname "$f"); echo "run $d"
    for l in $(grep -rl --include='*.log' -e "$pat" "$d"); do
      echo "=== $l"; cut -c1-250 "$l" | head -25
    done
    break
  fi
done
