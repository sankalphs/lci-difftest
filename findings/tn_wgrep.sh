#!/bin/bash
# TN: grep the step logs of the Nth newest WSL lci main run (private state). Usage: tn_wgrep.sh <ERE> [N=1]
R=/var/tmp/tn-state/state/runs
cd "$R" || exit 1
d=$(ls -t | sed -n "${2:-1}p")
echo "run $d"
grep -rhoE -- "$1" "$d" | sed 's#/var/tmp/tn-work/[^ .]*#<ws>#g' | sort | uniq -c | cut -c1-300
