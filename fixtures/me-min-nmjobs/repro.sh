# usage: bash repro.sh <new folder>   (LCI=<binary>)
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . && git add -A && git commit -qm one || exit 1
run() { echo "lci run $*"; $LCI run "$@" --json > ../out.json; echo "  exit $?"; python3 -c "import json;r=json.load(open('../out.json'))['result'];print('  ',{j['key']:j['status'] for j in r['jobs']}, 'reused', [x['job'] for x in r.get('reused') or []], 'warnings', r.get('warnings'));[print('  ',x['job'],x['tail'][-3:]) for x in r.get('failures') or []]"; }
run --isolate               # first run of a new clone
run --isolate --no-cache    # reuse is off
run --isolate               # second run of the same commit
