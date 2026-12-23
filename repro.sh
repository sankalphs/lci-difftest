# usage: bash repro.sh <new folder>   (LCI=<binary>), with a private HOME
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1
git init -q -b main r && cp -R "$F/." r && cd r && git remote add origin https://github.com/example/r.git && git add -A && git commit -qm one || exit 1
run() { echo "== $1"; shift; "$@" --json > ../out.json; echo "exit $?"; python3 -c "import json;r=json.load(open('../out.json'))['result'];print({j['key']:j['status'] for j in r['jobs']}, r.get('gaps'), r.get('warnings'), (r.get('parity') or {}).get('status', r.get('parity')))"; }
run 'empty caches, --isolate' $LCI run --isolate --no-cache
bash "$F/warm.sh" ../warm > /dev/null
run 'caches of daily work, --isolate' $LCI run --isolate --no-cache
run 'caches of daily work, --hosted' $LCI run --hosted --no-cache
