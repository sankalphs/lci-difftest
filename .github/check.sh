#!/usr/bin/env bash
# check.sh <phase>: print DIFF markers for state left by earlier jobs or runs.
p="$1"
fx="${WCFX:?}"
T="${TEMP:-${TMPDIR:-/tmp}}"
yn() { if [ -e "$1" ]; then echo yes; else echo no; fi; }
echo "INFO HOME=$HOME TEMP=${TEMP:-} TMPDIR=${TMPDIR:-} T=$T"
echo "INFO RUNNER_TEMP=$RUNNER_TEMP RUNNER_WORKSPACE=$RUNNER_WORKSPACE"
echo "INFO GITHUB_WORKSPACE=$GITHUB_WORKSPACE RUNNER_TOOL_CACHE=$RUNNER_TOOL_CACHE"
echo "INFO rw_entries: $(ls -A "$RUNNER_WORKSPACE" | head -20 | tr '\n' ' ')"
echo "DIFF::${p}_rw_marker=$(yn "$RUNNER_WORKSPACE/$fx-rw")"
echo "DIFF::${p}_rw_up_marker=$(yn "$GITHUB_WORKSPACE/../$fx-up")"
echo "DIFF::${p}_rt_marker=$(yn "$RUNNER_TEMP/$fx-rt")"
echo "DIFF::${p}_tmp_marker=$(yn "$T/$fx-tmp")"
echo "DIFF::${p}_tc_marker=$(yn "$RUNNER_TOOL_CACHE/$fx-tc")"
echo "DIFF::${p}_ws_untracked=$(yn "$GITHUB_WORKSPACE/$fx-untracked.txt")"
echo "DIFF::${p}_ws_ignored=$(yn "$GITHUB_WORKSPACE/build/$fx-ignored.txt")"
echo "DIFF::${p}_env=[${WC_FROM_ENV:-}]"
if command -v wctool >/dev/null 2>&1; then echo "DIFF::${p}_path_tool=yes"; else echo "DIFF::${p}_path_tool=no"; fi
echo "DIFF::${p}_git_status=[$(git -C "$GITHUB_WORKSPACE" status --porcelain --ignored | tr '\n' ' ')]"
