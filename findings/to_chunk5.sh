#!/usr/bin/env bash
# TO chunk 5: follow-up probes (#306, #374 part 2, #561 layer) and the 5b2d0a9 base rerun of ys-rem1 (finding 2).
cd /d/Coding/lci-difftest || exit 1
W() { MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 "$@"; }
F=/mnt/d/Coding/lci-difftest/findings
export LCI="$TEMP/to-bin/lci.exe" LCI_STATE_DIR='D:\to-scratch\to-state\state' LCI_TOOL_CACHE='D:\to-scratch\to-state\tools' LCI_ACTIONS_DIR='D:\to-scratch\to-state\actions'
echo "######## #306"
TEMP='D:\to-scratch\to-tmp' TMP='D:\to-scratch\to-tmp' PY=python bash findings/to_xx306.sh "$LCI" > findings/out_to_306_win.log 2>&1
W bash $F/to_wsl.sh env TMPDIR=/var/tmp bash $F/to_xx306.sh /tmp/to-bin/lci > findings/out_to_306_wsl.log 2>&1
echo "######## #374 part 2"
mkdir -p /d/to-scratch/yp
bash findings/to_yp2.sh "$LCI" /d/to-scratch/yp > findings/out_to_yp2_win.log 2>&1
W bash $F/to_wsl.sh bash $F/to_yp2.sh /tmp/to-bin/lci /var/tmp/to-yp > findings/out_to_yp2_wsl.log 2>&1
echo "######## #561 layer"
W bash $F/to_wsl.sh bash $F/to_reuse.sh /var/tmp/to-reuse > findings/out_to_reuse_wsl.log 2>&1
echo "######## finding 2 base"
mkdir -p /d/to-scratch/base-state/state /d/to-scratch/base-state/tools /d/to-scratch/base-state/actions
LCI_STATE_DIR='D:\to-scratch\base-state\state' LCI_TOOL_CACHE='D:\to-scratch\base-state\tools' LCI_ACTIONS_DIR='D:\to-scratch\base-state\actions' python findings/to_tool.py --base win ys-rem1
echo CHUNK5 DONE
