# usage: bash repro.sh <new folder>   (LCI=<binary>)
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . && git add -A && git add -f node_modules/own && git commit -qm one || exit 1
$LCI run > /dev/null 2>&1; echo "run 1: exit $?"; git status --short
git checkout -q . ; echo note > note.txt; git add note.txt; git commit -qm two
$LCI run > /dev/null 2>&1; echo "run 2 (npm ci reused): exit $?"; git status --short
