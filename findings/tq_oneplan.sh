#!/usr/bin/env bash
# TQ: run `lci plan --json` on single workflow files of a fixture, one scratch repo per file, and print the error.
# Usage: findings/tq_oneplan.sh <lci> <fixture> <file-stem>...   (scratch: $TEMP/tq-one, or /var/tmp/tq-one in WSL)
set -u
LCI=$1; FX=$2; shift 2
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BASE=${TQ_ONE:-${TEMP:-/var/tmp}/tq-one}
export LCI_STATE_DIR=$BASE/state LCI_ACTIONS_DIR=$BASE/actions
mkdir -p "$BASE" "$LCI_STATE_DIR" "$LCI_ACTIONS_DIR"
for f in "$@"; do
  d=$BASE/$f; rm -rf "$d"; mkdir -p "$d/.github/workflows"
  cp "$ROOT/fixtures/$FX/.github/workflows/$f.yml" "$d/.github/workflows/"
  ( cd "$d" || exit 1
    git init -q -b main . && git -c user.name=t -c user.email=t@example.invalid add -A && git -c user.name=t -c user.email=t@example.invalid commit -qm x
    "$LCI" plan --json 2>/dev/null | python -c "
import json,sys
d=json.load(sys.stdin); e=d.get('error')
if not e: print('$f: ok (no error)'); sys.exit()
for x in (e.get('details') or {}).get('errors') or [{'line': None, 'message': e.get('message')}]:
    print('$f:', x.get('line'), x.get('column'), x.get('message','')[:200])" )
done
