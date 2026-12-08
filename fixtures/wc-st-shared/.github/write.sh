#!/usr/bin/env bash
# write.sh: leave state for later jobs and runs (unique wc- names only).
set -e
fx="${WCFX:?}"
T="${TEMP:-${TMPDIR:-/tmp}}"
echo x > "$RUNNER_WORKSPACE/$fx-rw"
echo x > "$GITHUB_WORKSPACE/../$fx-up"
echo x > "$RUNNER_TEMP/$fx-rt"
echo x > "$T/$fx-tmp"
echo x > "$RUNNER_TOOL_CACHE/$fx-tc"
echo x > "$GITHUB_WORKSPACE/$fx-untracked.txt"
mkdir -p "$GITHUB_WORKSPACE/build" "$GITHUB_WORKSPACE/.wcbin"
echo x > "$GITHUB_WORKSPACE/build/$fx-ignored.txt"
printf '#!/bin/sh\necho wctool\n' > "$GITHUB_WORKSPACE/.wcbin/wctool"
chmod +x "$GITHUB_WORKSPACE/.wcbin/wctool"
echo "WC_FROM_ENV=1" >> "$GITHUB_ENV"
echo "$GITHUB_WORKSPACE/.wcbin" >> "$GITHUB_PATH"
echo "wrote markers for $fx"
