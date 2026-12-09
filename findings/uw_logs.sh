#!/bin/bash
# UW helper (WSL): print the lci log of one job of the last run in a difftest work clone.
# usage: bash uw_logs.sh <fixture> <job> [lci logs flags...]   (e.g. --leg 1 --step 4)
set -u
fx="$1"; job="$2"; shift 2
w=$(ls -dt "$HOME"/difftest-work/fx_"$fx"-* 2>/dev/null | head -1)
[ -n "$w" ] || { echo "no work dir for $fx"; exit 1; }
cd "$w" || exit 1
"$HOME/.local/bin/lci" logs "$job" --tail 0 "$@" 2>&1 | cut -c1-300 | tail -${UW_TAIL:-60}
