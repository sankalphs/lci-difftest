# usage: bash repro.sh <new folder> [lci run flags]   (LCI=<binary>), with a private HOME
F=$(cd "$(dirname "$0")" && pwd); LCI=${LCI:-lci}; mkdir "$1" && cd "$1" || exit 1; shift
git init -q -b main && git remote add origin https://github.com/example/r.git && cp -R "$F/." . || exit 1
show() { grep -rh DIFF .git/lci/runs/$(ls -t .git/lci/runs | grep -v json | head -1) --include='*.log' | sed 's/^/   /'; }
sed -i 's/=2/=1/' tool/mytool.py; git add -A; git commit -qm one; $LCI run "$@" > /dev/null 2>&1; echo "commit 1: exit $?"; show
cp "$F/tool/mytool.py" tool/; git commit -qam two; $LCI run "$@" > /dev/null 2>&1; echo "commit 2 (mytool.py prints 2): exit $?"; show
echo 'raise SystemExit("planted")' > tool/mytool.py; git commit -qam three; $LCI run "$@" > /dev/null 2>&1; echo "commit 3 (broken module): exit $?"; show
