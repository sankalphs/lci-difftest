# usage: bash repro.sh <new folder>   (LCI=<binary>), with a private HOME
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . && git add -A && git commit -qm one || exit 1
$LCI run --isolate --no-cache --json > ../out.json; echo "first run, --isolate --no-cache: exit $?"
python3 -c "import json;r=json.load(open('../out.json'))['result'];print('  ',{j['key']:j['status'] for j in r['jobs']}, 'warnings', r.get('warnings'));[print('  ',x['job'],x['tail'][-2:]) for x in r.get('failures') or []]"
