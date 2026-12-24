#!/bin/sh
# lci wrapper: host paths /tmp/ml* of a fixture go below $MLS/v, so a run leaves nothing in /tmp. Extra args: $ML_ARGS
set -e
grep -rl '/tmp/ml' .github/workflows >/dev/null 2>&1 && { sed -i "s#/tmp/ml#$MLS/v/ml#g; s#/tmp//ml1/../ml1#$MLS/v//ml1/../ml1#g" .github/workflows/*; git commit -qam local; } || true
exec timeout -k 10 ${ML_TIMEOUT:-560} ${ML_LCI:-/root/.local/bin/lci} "$@" $ML_ARGS
