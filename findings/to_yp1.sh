#!/usr/bin/env bash
# TO copy (LCI from env, lci MAIN): yp finding 1: workflow inputs that git ignores (a called workflow, a local
# action, a workflow file) are planned and run from disk, and their edits
# reuse the cached pass. GitHub never sees them.
# Usage: bash yp_1_ignored.sh <scratch-dir outside any git work tree>
set -u
BASE=$1; mkdir -p "$BASE"
git -C "$BASE" rev-parse --show-toplevel >/dev/null 2>&1 && { echo "refuse: inside a work tree"; exit 2; }
case "$(uname -s)" in MINGW*|MSYS*) LCI=${LCI:-lci}; PY=python; RUNS=windows-latest;; *) LCI=${LCI:-/tmp/to-bin/lci}; PY=python3; RUNS=ubuntu-latest;; esac
R=$BASE/yp1; rm -rf "$R"; mkdir -p "$R/.github/workflows" "$R/.github/actions/a"; cd "$R" || exit 2
git init -q -b main; git config user.name yp; git config user.email yp@example.invalid; git config core.autocrlf false
# Tracked: two caller workflows. Ignored (.git/info/exclude; a .gitignore entry acts the same):
# the callee, the local action and one more workflow file.
printf '.github/workflows/callee.yml\n.github/workflows/extra.yml\n.github/actions/\n' > .git/info/exclude
cat > .github/workflows/call.yml <<'EOF'
on: push
jobs:
  call:
    uses: ./.github/workflows/callee.yml
EOF
cat > .github/workflows/act.yml <<EOF
on: push
jobs:
  act:
    runs-on: $RUNS
    steps:
      - uses: ./.github/actions/a
EOF
cat > .github/workflows/callee.yml <<EOF
on: workflow_call
jobs:
  c:
    runs-on: $RUNS
    steps:
      - run: exit 0
        shell: bash
EOF
cat > .github/workflows/extra.yml <<EOF
on: push
jobs:
  extra:
    runs-on: $RUNS
    steps:
      - run: exit 0
        shell: bash
EOF
printf 'name: a\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > .github/actions/a/action.yml
git add -A; git commit -qm "two tracked workflows"
echo "tracked files:"; git ls-files | sed 's/^/  /'
echo "status: [$(git status --porcelain --untracked-files=normal --ignore-submodules=none)]"
sum() { "$PY" - "$1" <<'EOF'
import json,sys
d=json.load(open(sys.argv[1]))
r=d.get("result") or {}
legs=[f"{j['key']}={l['status']}{'/cached' if l.get('cached') else ''}" for j in r.get("jobs",[]) for l in j.get("legs",[])]
print(f"  ok={d.get('ok')} cache.off={(r.get('cache') or {}).get('off')!r} legs_cached={(r.get('summary') or {}).get('legs_cached')} workspace={r.get('workspace')} | "+" ".join(legs))
EOF
}
for mode in shared isolate; do
  F=""; [ $mode = isolate ] && F=--isolate
  echo "== $mode: run 1"; "$LCI" run --json --parallel 2 $F > "$BASE/yp1.$mode.1.json"; sum "$BASE/yp1.$mode.1.json"
done
echo "== lci status --json (guard after the last run)"
"$LCI" status --json > "$BASE/yp1.status.json"; "$PY" -c "import json,sys;d=json.load(open(sys.argv[1]));r=d['result'];print('  guard=',json.dumps(r.get('guard')),' local.ok=',(r.get('local') or {}).get('ok'))" "$BASE/yp1.status.json"
echo "== edit the ignored files: exit 0 -> exit 7"
sed -i 's/exit 0/exit 7/' .github/workflows/callee.yml .github/workflows/extra.yml .github/actions/a/action.yml
echo "status: [$(git status --porcelain --untracked-files=normal --ignore-submodules=none)]"
for mode in shared isolate; do
  F=""; [ $mode = isolate ] && F=--isolate
  echo "== $mode: run 2 (cache on)"; "$LCI" run --json --parallel 2 $F > "$BASE/yp1.$mode.2.json"; sum "$BASE/yp1.$mode.2.json"
  echo "== $mode: run 3 (--no-cache)"; "$LCI" run --json --parallel 2 $F --no-cache > "$BASE/yp1.$mode.3.json"; sum "$BASE/yp1.$mode.3.json"
done
echo "== drop act.yml (commit), restore exit 0 in the ignored files, isolated run, then lci status"
git rm -q .github/workflows/act.yml; git commit -qm "only call.yml tracked"
sed -i 's/exit 7/exit 0/' .github/workflows/callee.yml .github/workflows/extra.yml .github/actions/a/action.yml
"$LCI" run --json --parallel 2 --isolate > "$BASE/yp1.iso_only.json"; sum "$BASE/yp1.iso_only.json"
"$LCI" status --json > "$BASE/yp1.status2.json"; "$PY" -c "import json,sys;d=json.load(open(sys.argv[1]));r=d['result'];print('  guard=',json.dumps(r.get('guard')),' clean=',r.get('clean'),' local=',json.dumps({k:(r.get('local') or {}).get(k) for k in ('ok','full','description')}))" "$BASE/yp1.status2.json"
