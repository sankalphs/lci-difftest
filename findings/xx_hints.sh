#!/usr/bin/env bash
# xx: error hints that do not fit the flag that failed (ADR 0054: every hint names a concrete next
# command with real flags). Usage: bash xx_hints.sh [lci]
LCI=${1:-lci}
d=$(mktemp -d)
git init -q -b main "$d/r" && cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n' > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
"$LCI" run --json > /dev/null
for a in "run --secret-file $d/nope.env --json" "run --rerun nope --json" "run --tag  --json" "plan --tag v9.9.9 --json" "tools install --json"; do
  echo "lci $a -> $("$LCI" $a; echo " exit $?")"
done
"$LCI" run --tag "" --json; echo " exit $?"
cd / && rm -rf "$d"
