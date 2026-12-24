# usage: bash repro.sh <new folder> [lci run flags]   (LCI=<binary>) commit 2 renames crates/http to crates/net and app/http to app/web
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1; shift
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . || exit 1
git add -A; git mv crates/net crates/http; git mv app/web app/http; sed -i 's/"net"/"http"/' crates/http/Cargo.toml; sed -i 's#crates/net#crates/http#' .github/workflows/ci.yml; git add -A; git commit -qm one
git mv crates/http crates/net; git mv app/http app/web; sed -i 's/"http"/"net"/' crates/net/Cargo.toml; sed -i 's#crates/http#crates/net#' .github/workflows/ci.yml; git commit -qam two
run() { $LCI run "$@" --json > ../out.json; echo "exit $?"; python3 -c "import json;r=json.load(open('../out.json'))['result'];print('  ',{j['key']:j['status'] for j in r['jobs']}, 'warnings', r.get('warnings'));[print('  ',x['job'],x['tail']) for x in r.get('failures') or []]" | cut -c1-500; }
git checkout -q HEAD~1; echo "commit 1"; run "$@"
git checkout -q main; echo "commit 2 (as after git pull)"; git status --short; run "$@"
git status --short --ignored
