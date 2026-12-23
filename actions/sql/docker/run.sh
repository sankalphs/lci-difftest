#!/bin/bash
set -eo pipefail
out=$(mariadb -N -h "$1" -u root app < "$2")
n=$(printf '%s' "$out" | grep -c '' || true)
echo "rows=$n" >> "$GITHUB_OUTPUT"
echo "DIFF::sql.$(basename "$2" .sql)=$(echo "$out" | tr '\n' ',')"
if [ -n "$INPUT_EXPECT" ] && [ "$out" != "$INPUT_EXPECT" ]; then echo "::error file=$2::unexpected result"; exit 3; fi
