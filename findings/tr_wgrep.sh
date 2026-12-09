#!/bin/bash
# usage: tr_wgrep.sh <workflow-file-name> <grep-regex> [max-lines]
# greps the step logs of the newest WSL tr-state run that has <workflow-file-name>
d=$(ls -d /var/tmp/tr-state/state/runs/*/"$1" 2>/dev/null | sort | tail -1)
[ -n "$d" ] || { echo "no run for $1"; exit 0; }
echo "run: $(basename "$(dirname "$d")")"
grep -rhE -- "$2" "$d" | head -"${3:-10}" | cut -c1-300
