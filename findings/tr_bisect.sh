#!/bin/bash
# TR: build lci at a commit in the tr-main worktree and run tr_postord.sh. Usage: tr_bisect.sh <commit>...
set -u
R=$(cd "$(dirname "$0")/.." && pwd) || exit 1
WT=$(cygpath -m "$TEMP")/tr-main
B=$(cygpath -m "$TEMP")/tr-bisect
mkdir -p "$B" || exit 1
export LCI_STATE_DIR="$TEMP/tr-state/state" LCI_ACTIONS_DIR="$TEMP/tr-state/actions" LCI_TOOL_CACHE="$TEMP/tr-state/tools"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
for c in "$@"; do
  git -C "$WT" checkout -q --detach "$c" || exit 1
  (cd "$WT" && go build -o "$B/lci-$c.exe" ./cmd/lci) || { echo "build $c failed"; continue; }
  echo "== $c $(git -C "$WT" log -1 --format=%s | cut -c1-80)"
  bash "$R/findings/tr_postord.sh" "$(cygpath -m "$TEMP")/tr-po/b-$c" "$B/lci-$c.exe" 2>&1 | tail -1
  rm -f "$B/lci-$c.exe"
done
git -C "$WT" checkout -q --detach 4b225af1
