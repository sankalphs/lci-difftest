#!/usr/bin/env bash
# xx: agents.md "lci never prompts, never opens a pager and never reads stdin". A step that runs `cat`
# with lci's stdin an open pipe: the run must not wait for the pipe. Usage: bash xx_stdin.sh [lci]
set -e
LCI=${1:-lci}
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) RO=windows-latest;; *) RO=ubuntu-latest;; esac
d=$(mktemp -d)
git init -q -b main "$d/r"
cd "$d/r" || exit 1
mkdir -p .github/workflows
printf 'on: push\njobs:\n  a:\n    runs-on: %s\n    steps:\n      - shell: bash\n        run: cat; echo done\n' "$RO" > .github/workflows/ci.yml
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
s=$(date +%s)
(sleep 15; echo FROM_STDIN) | "$LCI" run --json > out.json || true
grep -o '"seconds":[0-9.]*' out.json | tail -1   # lci run time; ~15 = it waited for stdin
"$LCI" logs a --step 1 --tail 5 || true
cd / && rm -rf "$d"
