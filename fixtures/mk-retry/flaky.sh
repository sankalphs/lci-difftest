#!/bin/bash
# flaky.sh <name> <n>: fails until it was called n times (the count is kept in $RUNNER_TEMP)
f="$RUNNER_TEMP/count-$1"; c=$(( $(cat "$f" 2>/dev/null || echo 0) + 1 )); echo "$c" > "$f"
echo "call $c of $1"; [ "$c" -ge "$2" ]
