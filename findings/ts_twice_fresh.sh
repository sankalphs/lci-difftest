#!/bin/bash
# TS: #595 check on main: fresh state dir + fresh clone of fx/<fx> (default vz-hk), run twice (uo_twice.sh).
# Usage: ts_twice_fresh.sh [fx]   (LCI set by the caller: ts_wsl.sh on Linux; Git Bash on Windows sets LCI itself)
H=$(cd "$(dirname "$0")" && pwd)
FX=${1:-vz-hk}
if [ -n "$TS_WIN" ]; then B="$(cygpath -u "$TEMP")/ts-twice"; else B=/var/tmp/ts-twice; fi
export LCI_STATE_DIR="$B/state-fresh"
rm -rf "$B"
mkdir -p "$LCI_STATE_DIR"
git clone -q --branch "fx/$FX" https://github.com/sankalphs/lci-difftest "$B/c" || exit 1
"$LCI" version
bash "$H/ts_twice.sh" "$B/c" "${PY:-python3}"
rm -rf "$B"
