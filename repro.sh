# usage: bash repro.sh <new folder>   (LCI=<binary>), with a private HOME
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1
git init -q -b main r && cp -R "$F/." r && cd r && git remote add origin https://github.com/example/r.git && git add -A && git commit -qm one || exit 1
$LCI run --isolate --no-cache > /dev/null 2>&1; echo "new HOME: exit $?"
(cd .. && echo '{a: 1}' > x.json5 && npx --yes json5 --validate x.json5)      # used once in any other folder
$LCI run --isolate --no-cache > /dev/null 2>&1; echo "after npx json5 elsewhere, --isolate: exit $?"
$LCI run --hosted --no-cache > /dev/null 2>&1; echo "after npx json5 elsewhere, --hosted: exit $?"
