#!/bin/bash
# UW helper (WSL): print a job log of the last lci run with long lines cut to their last N chars.
# usage: bash uw_rawlog.sh <fixture> <job> [lci logs flags...]
set -u
fx="$1"; job="$2"; shift 2
w=$(ls -dt "$HOME"/difftest-work/fx_"$fx"-* 2>/dev/null | head -1)
cd "$w" || exit 1
"$HOME/.local/bin/lci" logs "$job" --tail 0 "$@" 2>&1 | awk -v k="${UW_KEEP:-700}" '{ if (length($0) > 400) print "..." substr($0, length($0)-k); else print }' | tail -${UW_TAIL:-40}
