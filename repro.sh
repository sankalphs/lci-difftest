# usage: bash repro.sh <new folder> [lci run flags]   (LCI=<binary>) commit 2 takes the next version of the library
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1; shift
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . && echo fx/me-lib-a > lib.branch && git add -A && git commit -qm one || exit 1
run() { $LCI run "$@" --json > ../out.json; echo "  exit $?"; python3 -c "import json;r=json.load(open('../out.json'))['result'];print('  ',{j['key']:j['status'] for j in r['jobs']}, 'reused', len(r.get('reused') or []), 'warnings', r.get('warnings'));[print('  ',x['job'],x['tail'][:4]) for x in r.get('failures') or []]"; }
echo "commit 1"; run "$@"
echo fx/me-lib-b > lib.branch; git commit -qam two; echo "commit 2"; run "$@"; echo "commit 2, --no-cache"; run "$@" --no-cache
