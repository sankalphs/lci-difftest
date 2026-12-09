#!/usr/bin/env bash
# TO: #374 part 2 (without the ignored callee, which makes main refuse the whole run).
# Tracked act.yml uses ./.github/actions/a (ignored); ignored extra.yml is a push workflow.
# GitHub: act.yml fails (action not in the commit), extra.yml does not exist.
LCI=${1:?lci}; BASE=${2:?scratch dir}
case "$(uname -s)" in MINGW*|MSYS*) PY=python; RUNS=windows-latest;; *) PY=python3; RUNS=ubuntu-latest;; esac
rm -rf "$BASE/yp2"; mkdir -p "$BASE/yp2" && cd "$BASE/yp2" || exit 1
git init -q -b main .
mkdir -p .github/workflows .github/actions/a
printf 'on: push\njobs:\n  act:\n    runs-on: %s\n    steps:\n      - uses: ./.github/actions/a\n' "$RUNS" > .github/workflows/act.yml
printf 'on: push\njobs:\n  extra:\n    runs-on: %s\n    steps:\n      - run: exit 0\n        shell: bash\n' "$RUNS" > .github/workflows/extra.yml
printf 'name: a\ndescription: d\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > .github/actions/a/action.yml
printf '.github/workflows/extra.yml\n.github/actions/a/\n' >> .git/info/exclude
git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
[ -n "$TO_OLD" ] && touch -d '1 hour ago' .github/actions/a/action.yml .github/actions/a .github/workflows/extra.yml
echo "tracked: $(git ls-files | tr '\n' ' ')  status: [$(git status --porcelain)]"
sum() { "$PY" -c '
import json,sys
d=json.load(open(sys.argv[1]))
r=d.get("result") or {}
print("  ok", d.get("ok"), "error", json.dumps(d.get("error"))[:300])
for j in r.get("jobs", []):
    for l in j.get("legs") or []:
        print("   ", j.get("key"), l.get("status"), l.get("reason"), (l.get("error") or "")[:160])
' "$1"; }
for mode in shared isolate; do
  f=""; [ $mode = isolate ] && f="--isolate"
  echo "== $mode"; "$LCI" run --json --parallel 1 --no-cache $f > "$BASE/yp2.$mode.json"; sum "$BASE/yp2.$mode.json"
done
cd "$BASE" && rm -rf "$BASE/yp2"
