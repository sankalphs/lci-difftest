#!/bin/bash
# TS: #595 cross-run reuse check with ut-npm (no install scripts) and #612 ta-min-rev without revwf.yml.
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
WSLRUN() { MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 "$@"; }
F=/mnt/d/Coding/lci-difftest/findings
echo "=== 595 linux ut-npm"
WSLRUN -e bash -c "TS_ARGS='' bash $F/ts_wsl.sh bash $F/ts_twice_fresh.sh ut-npm"
echo "=== 595 windows ut-npm"
TS_ARGS="" TS_WIN=1 PY=python LCI="$TEMP/ts-bin/lci.exe" LCI_ACTIONS_DIR="$TEMP/ts-state/actions" bash findings/ts_twice_fresh.sh ut-npm
echo "=== rev linux"
WSLRUN -e bash $F/ts_wsl.sh bash $F/ts_rev.sh /var/tmp/ts-rev
echo "=== rev windows"
PY=python LCI="$TEMP/ts-bin/lci.exe" LCI_ACTIONS_DIR="$TEMP/ts-state/actions" bash findings/ts_rev.sh "$(cygpath -u "$TEMP")/ts-rev"
echo "=== ts_595 done"
