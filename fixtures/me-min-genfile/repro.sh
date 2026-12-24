# usage: bash repro.sh <new folder>   (LCI=<binary>) two commits; the fixture folder holds the second one
set -e
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1"; cd "$1"
git init -q -b main; git remote add origin https://github.com/example/r.git
cp -R "$F/.github" "$F/Makefile" "$F/test.sh" .
echo 'id name' > schema.txt; echo 'echo id name' > schema_gen.sh
echo 'rule: A B' > grammar.y; echo 'table of A B' > grammar_tab.txt
git add -A; git commit -qm 'one'
set +e
show() { (cd .git/lci/runs/$(ls -t .git/lci/runs | grep -v json | head -1) && grep -rE 'generate|up to date|DIFF|is old|bison' --include='*.log' . | sed 's/^/    /'); }
$LCI run --isolate > /dev/null; echo "commit 1, --isolate: exit $?"
echo 'id name email' > schema.txt; cp "$F/grammar.y" .; git commit -qam 'new field, schema_gen.sh forgotten'
$LCI run --isolate > /dev/null; echo "commit 2, --isolate: exit $?"; show
LCI_SLOTS=0 $LCI run --isolate --no-cache > /dev/null; echo "commit 2, --isolate, LCI_SLOTS=0: exit $?"
show
