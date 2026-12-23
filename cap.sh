#!/bin/bash
# cap.sh <key> <command...>: run the command, then print its normalized output, job summary and exit code as DIFF lines
key=$1; shift
: > "$GITHUB_STEP_SUMMARY"
"$@" > "$RUNNER_TEMP/$key.out" 2> "$RUNNER_TEMP/$key.err"; code=$?
norm() { sed -E -e "s#$GITHUB_WORKSPACE#WS#g" -e "s#$RUNNER_TEMP#RT#g" -e "s#$RUNNER_TOOL_CACHE#TC#g" -e "s#$GITHUB_SHA#SHA#g" -e "s#$GITHUB_REPOSITORY#REPO#g" \
  -e 's/[0-9]+(\.[0-9]+)? ?(ms|s|µs|m)\b/T/g' -e 's/[0-9]{2}:[0-9]{2}:[0-9]{2}/T/g' -e 's/in [0-9.]+s/in T/g' -e 's/\x1b/<ESC>/g' "$1" | awk -v k="$2" 'BEGIN{IGNORECASE=1} {gsub(/%/,"%25"); printf "DIFF::%s.%03d=|%s\n", k, NR, $0}'; }
echo "DIFF::$key.exit=$code"
norm "$RUNNER_TEMP/$key.out" "$key.out"; norm "$RUNNER_TEMP/$key.err" "$key.err"; norm "$GITHUB_STEP_SUMMARY" "$key.sum"
echo "::group::raw"; cat "$RUNNER_TEMP/$key.out"; cat "$RUNNER_TEMP/$key.err" >&2; echo; echo "::endgroup::"
exit 0
