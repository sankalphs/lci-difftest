#!/usr/bin/env bash
# xx: guard.incomplete error.details.gaps is a list of ids from `lci post`, a number from
# `lci run --require-parity`. Usage: bash xx_gaps.sh [lci]. No GitHub remote: post stops at the guard.
set -e
LCI=${1:-lci}
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) RO=windows-latest;; *) RO=ubuntu-latest;; esac
d=$(mktemp -d)
git init -q -b main "$d/r"
cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: %s\n    steps:\n      - run: echo ok\n      - uses: some-owner-xx/unknown-action@v1\n' "$RO" > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
"$LCI" run --json > /dev/null || true
echo "lci post --json                 -> $("$LCI" post --json || true)"
echo "lci run --require-parity --json -> $("$LCI" run --require-parity --json | grep -o '"error":.*' || true)"
cd / && rm -rf "$d"
