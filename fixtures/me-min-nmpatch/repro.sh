# usage: bash repro.sh <new folder> [lci run flags]   (LCI=<binary>) two commits; the fixture folder holds the second one
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1; shift
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . || exit 1
# commit 1: both jobs have the patch step
python3 - <<'P'
p='.github/workflows/ci.yml'; a,b=open(p).read().split('  unpatched:'); open(p,'w').write(a+'  unpatched:'+b.replace('- run: npm ci\n','- run: npm ci\n      - run: patch node_modules/ms/index.js < ms.patch\n',1))
P
git add -A; git commit -qm one
run() { $LCI run "$@" --json > ../out.json; echo "exit $?"; python3 -c "import json;r=json.load(open('../out.json'))['result'];print('  ',{j['key']:j['status'] for j in r['jobs']}, 'reused', len(r.get('reused') or []), 'warnings', r.get('warnings'));[print('  ',x['job'],x.get('error') or x.get('tail')) for x in r.get('failures') or []]" | cut -c1-400; }
echo "commit 1"; run "$@"
cp "$F/.github/workflows/ci.yml" .github/workflows/ci.yml; git commit -qam 'unpatched: no patch step'
echo "commit 2"; run "$@"
echo "commit 2, --no-cache (npm ci runs)"; run --no-cache "$@"
