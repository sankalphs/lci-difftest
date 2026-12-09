#!/bin/bash
# TN WSL helpers. Usage:
#   tn_wsl_misc.sh lastresult <dst>      copy result.json of the newest main run (/var/tmp/tn-state) to <dst>
#   tn_wsl_misc.sh vx <findings_dir>     run tn_vx.sh with the main build and the private main dirs
#   tn_wsl_misc.sh vmseed <difftest_dir> make main lci install node 22.23.5 into /var/tmp/tn-state-vm
set -u
case "$1" in
lastresult)
  R=/var/tmp/tn-state/state/runs
  d=$(ls -t "$R" | head -n 1)
  cp "$R/$d/result.json" "$2" && echo "copied $d -> $2" ;;
vx)
  export LCI=/tmp/tn-bin/lci LCI_STATE_DIR=/var/tmp/tn-state/state LCI_TOOL_CACHE=/var/tmp/tn-state/tools LCI_ACTIONS_DIR=/var/tmp/tn-state/actions
  bash "$2/tn_vx.sh" /var/tmp/tn-vx "$2/../fixtures" "$2/out_tn_vx_wsl" ;;
vmseed)
  bash "$2/findings/tn_local.sh" /tmp/tn-bin/lci /var/tmp/tn-state-vm "$2/fixtures/tn-vmseed" /var/tmp/tn-work-vmseed "$2/findings/out_tn_vmseed_linux.json" ;;
*) echo "usage"; exit 2 ;;
esac
