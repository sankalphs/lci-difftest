#!/usr/bin/env bash
# Lists the files under src/ that changed since the release base commit.
set -euo pipefail
BASE=$(cat .ci/base-sha)
files=$(git diff --name-only "$BASE" HEAD)
n=$(printf '%s\n' "$files" | grep -c '^src/' || true)
echo "DIFF::changed_src=$n"
