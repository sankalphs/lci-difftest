#!/usr/bin/env bash
# xx: cli-contract.md: "A parse error is still one JSON envelope when --json appears anywhere before --".
# When --json is taken as the value of the flag before it, or given as --json=<not a bool>, the
# parse error is printed as text on stderr and stdout is empty.
# Usage: bash xx_json_value.sh [lci]
LCI=${1:-lci}
d=$(mktemp -d); cd "$d" || exit 1
for a in "run --parallel --json" "logs x --step --json" "plan --event --json" "version --json=maybe" "--json=1x version"; do
  "$LCI" $a > o.txt 2> e.txt; rc=$?
  echo "lci $a -> exit $rc stdout=[$(cat o.txt)] stderr=[$(tr '\n' '|' < e.txt)]"
done
cd / && rm -rf "$d"
