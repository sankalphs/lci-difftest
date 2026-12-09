#!/usr/bin/env bash
# TO: CLI-contract issues #301-#307 on a given lci binary (no post, no push: campaign rule).
# Usage: bash findings/to_xx.sh <lci> <part>   part: norun | run
# State: LCI_STATE_DIR/LCI_ACTIONS_DIR must be set by the caller (private dirs).
LCI=$1; PART=$2
F=$(cd "$(dirname "$0")" && pwd)
if [ "$PART" = norun ]; then
  echo "== #301 bare repo"
  d=$(mktemp -d); git init -q --bare "$d/bare.git"; cd "$d/bare.git" || exit 1
  for args in "status --json" "status --local --json" "plan --json" "init --json"; do
    out=$("$LCI" $args 2>&1); rc=$?
    echo "lci $args -> exit $rc: ${out:0:400}"
  done
  echo "files in git dir: $(ls -a | tr '\n' ' ')"
  cd / && rm -rf "$d"
  echo "== #303 replay exit codes"
  bash "$F/xx_replay_exit.sh" "$LCI" 2>&1 | cut -c1-400
  echo "help: run $("$LCI" help --json | python -c 'import json,sys;print([c["exit_codes"] for c in json.load(sys.stdin)["result"]["commands"] if c["name"]=="run"])')"
  echo "== #305 json value"
  bash "$F/xx_json_value.sh" "$LCI" 2>&1 | cut -c1-400
else
  echo "== #307 hints"
  bash "$F/xx_hints.sh" "$LCI" 2>&1 | cut -c1-500
  echo "== #302 shell override"
  bash "$F/xx_bash_override.sh" "$LCI" 2>&1 | cut -c1-600
  echo "== #304 budget"
  bash "$F/xx_budget_min.sh" "$LCI" 2>&1 | cut -c1-600
  echo "== #306 gaps (run --require-parity only)"
  d=$(mktemp -d); git init -q -b main "$d/r"; cd "$d/r" || exit 1
  mkdir -p .github/workflows
  printf 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: some-owner-xx/unknown-action@v1\n' > .github/workflows/ci.yml
  git add -A && git -c user.name=x -c user.email=x@example.invalid commit -qm init
  "$LCI" run --json > /dev/null
  echo "lci run --require-parity --json -> $("$LCI" run --require-parity --json | grep -o '"error":.*' | cut -c1-400)"
  cd / && rm -rf "$d"
fi
