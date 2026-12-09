#!/bin/bash
# TN chain 2: in-scope checks after batch 4 was stopped. One lci run at a time.
cd /d/Coding/lci-difftest || exit 1
T=$(cygpath -m "$TEMP")
F=/mnt/d/Coding/lci-difftest/findings
W() { MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 "$@"; }
gate() { python -c "import sys; sys.path.insert(0,'findings'); sys.argv=['x']; import tn_tool; print('free MB', tn_tool.mem_gate())"; }
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
MAIN="$T/tn-bin/lci.exe"
BASE=$(cygpath -m ~/AppData/Local/Programs/lci/lci.exe)
step() { echo "=== $* $(date -u +%H:%M:%S)"; }

step A concval
python findings/tn_tool.py --tag r2 win vn-min-concval
d=$(ls -t "$T/tn-state/state/runs" | head -n 1); cp "$T/tn-state/state/runs/$d/result.json" "$T/tn_concval_win.json" && echo "win result $d"
python findings/tn_tool.py --tag r2 wsl vn-min-concval
W bash $F/tn_wsl_misc.sh lastresult /var/tmp/tn_concval_linux.json

step B runnum
python findings/tn_tool.py --tag r2 win wz-min-runnum
d=$(ls -t "$T/tn-state/state/runs" | head -n 1); cp "$T/tn-state/state/runs/$d/result.json" "$T/tn_runnum_win.json" && echo "win result $d"

step C vx
gate
( export LCI="$MAIN" LCI_STATE_DIR="$T/tn-state/state" LCI_TOOL_CACHE="$T/tn-state/tools" LCI_ACTIONS_DIR="$T/tn-state/actions"
  bash findings/tn_vx.sh "$T/tn-vx" "$(pwd -W)/fixtures" "$(pwd -W)/findings/out_tn_vx_win" )
( export LCI="$BASE" LCI_STATE_DIR="$T/tn-state-base/state" LCI_TOOL_CACHE="$T/tn-state-base/tools" LCI_ACTIONS_DIR="$T/tn-state-base/actions"
  mkdir -p "$LCI_STATE_DIR" "$LCI_TOOL_CACHE" "$LCI_ACTIONS_DIR"
  bash findings/tn_vx.sh "$T/tn-vx-base" "$(pwd -W)/fixtures" "$(pwd -W)/findings/out_tn_vx_base" )
gate
W bash $F/tn_wsl_misc.sh vx $F

step D trim
gate
bash findings/tn_local.sh "$MAIN" "$T/tn-state" "$(pwd -W)/fixtures/vy-min-trim" "$T/tn-work/trim-main" "$(pwd -W)/findings/out_tn_trim_main.json" 's#"./.github/actions/show "#./.github/actions/show#'
bash findings/tn_local.sh "$BASE" "$T/tn-state-base" "$(pwd -W)/fixtures/vy-min-trim" "$T/tn-work/trim-base" "$(pwd -W)/findings/out_tn_trim_base.json" 's#"./.github/actions/show "#./.github/actions/show#'
bash findings/tn_local.sh "$BASE" "$T/tn-state-base" "$(pwd -W)/fixtures/vy-min-trim" "$T/tn-work/trim-base2" "$(pwd -W)/findings/out_tn_trim_base_asis.json" 's#needs: "a "#needs: a#; s#id: " sid "#id: sid#; /id: |/{N;s#id: |\n *lit#id: lit#}'

step E vz
for fx in vz-hk vz-hksnap vz-nest vz-keys2; do
  gate; python findings/tn_vz.py win $fx
  gate; python findings/tn_vz.py linux $fx
  python findings/tn_vz.py compare $fx
done

step F warm
python findings/tn_tool.py --tag warm both wx-v7-native wy-pyspec wx-baseurl

step G vm
gate
bash findings/tn_local.sh "$MAIN" "$T/tn-state-vm" "$(pwd -W)/fixtures/tn-vmseed" "$T/tn-work/vmseed" "$(pwd -W)/findings/out_tn_vmseed_win.json"
gate
W bash $F/tn_wsl_misc.sh vmseed /mnt/d/Coding/lci-difftest
TN_FORCE=1 TN_SUFFIX=-vm python findings/tn_tool.py --tag vm both vm-nodefork2 vm-noderun

step H subssh
TN_FORCE=1 timeout 1500 python findings/tn_tool.py --tag ssh both vv-subssh
echo "CHAIN2-DONE $(date -u +%H:%M:%S)"
