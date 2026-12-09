#!/bin/bash
# #211 cross-lock check (Git Bash). Usage: tq_xl.sh <lci.exe>
# One clone on C: (%TEMP%/tq-xl/cl, made by WSL git). Windows lci runs job win, WSL lci runs job lin, at once.
# Both use the default state dir <git-common-dir>/lci, so they share the concurrency group directory.
set -u
LCI=$1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
U=$(cygpath -m "$TEMP")
MNT=/mnt/c${U#[Cc]:}
D="$TEMP/tq-xl"; mkdir -p "$D" || exit 1
WS=/mnt/d/Coding/lci-difftest/findings/tq_xl_wsl.sh
MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 bash $WS clone "$MNT/tq-xl/cl" || exit 1
cd "$D/cl" || exit 1
unset LCI_STATE_DIR
export LCI_ACTIONS_DIR="$TEMP/tq-state/actions" LCI_TOOL_CACHE="$TEMP/tq-state/tools"
( "$LCI" run --json --os-policy strict --no-cache --parallel 1 --job win > "$D/win.json" 2>"$D/win.err"; echo "win rc=$?" ) &
MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 env TQ_WSL_LCI=${TQ_WSL_LCI:-/tmp/tq-bin/lci} bash $WS run "$MNT/tq-xl/cl" "$MNT/tq-xl/lin.json"
wait
echo "== markers"
grep -rhoa "T::[a-z_]*=[0-9]*" "$D/cl/.git/lci" 2>/dev/null | sort -u
echo "== ok fields"
grep -o '"ok": *[a-z]*' "$D/win.json" "$D/lin.json"
