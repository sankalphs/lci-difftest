#!/usr/bin/env bash
# TO: #345 check: is the yj-min-qerr secret masked in the newest WSL result and logs?
for f in $(ls -t /var/tmp/to-state/state/runs/*/result.json); do
  if grep -q 'fx/yj-min-qerr"' "$f"; then
    d=$(dirname "$f"); echo "run $d"
    echo "files with q-22: $(grep -rl 'q-22' "$d" | wc -l)"
    grep -o '"error": "[^"]\{0,20\}[^,]\{0,120\}' "$f" | grep -v '"error": ""' | head -5
    break
  fi
done
