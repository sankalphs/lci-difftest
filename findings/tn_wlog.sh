#!/bin/bash
# TN: print the lines matching ERE from every step log of one WSL main run. Usage: tn_wlog.sh <run_id> <ERE>
R=/var/tmp/tn-state/state/runs
cd "$R/$1" || exit 1
for f in $(find . -name '*.log' | sort); do
  grep -nE -- "$2" "$f" | sed "s#^#$f:#; s#/home/[^/ ]*#~#g" | cut -c1-260
done
