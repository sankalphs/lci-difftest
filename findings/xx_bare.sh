#!/usr/bin/env bash
# xx: lci status/post/push in a bare repository exit 10 with internal.error ("a bug in lci").
# Usage: bash xx_bare.sh [lci]   (Git Bash on Windows or Linux). Uses a temp dir outside any repo.
LCI=${1:-lci}
d=$(mktemp -d)
git init -q --bare "$d/bare.git"
cd "$d/bare.git" || exit 1
for args in "status --json" "status --local --json" "post --json" "push --json" "plan --json"; do
  out=$("$LCI" $args); rc=$?
  echo "lci $args -> exit $rc: $out"
done
cd / && rm -rf "$d"
