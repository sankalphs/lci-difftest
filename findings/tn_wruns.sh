#!/bin/bash
# TN: list the N newest WSL main runs with their workflow/job dirs, and grep one pattern in each. Usage: tn_wruns.sh N [ERE]
R=/var/tmp/tn-state/state/runs
cd "$R" || exit 1
for d in $(ls -t | head -n "${1:-6}"); do
  echo "run $d: $(find "$d" -mindepth 2 -maxdepth 2 -type d | sed "s#^$d/##" | tr '\n' ' ')"
  [ -n "${2:-}" ] && grep -rhoE -- "$2" "$d" | sed 's#/home/[^/ ]*#~#g; s#/var/tmp/[^ ]*#<tmp>#g' | sort | uniq -c | head -5 | cut -c1-250
done
