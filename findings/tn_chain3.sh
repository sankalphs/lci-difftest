#!/bin/bash
# TN chain 3: redo the Linux vm legs with the seed (WSL /tmp/tn-bin was cleared before chain 2 step G).
cd /d/Coding/lci-difftest || exit 1
export PYTHONIOENCODING=utf-8 GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
SRC=$(wslpath_dummy=1; cygpath -w "$TEMP/tn-bin/lci-linux")
WSRC="/mnt/c${SRC#C:}"; WSRC="${WSRC//\\//}"
echo "=== restore bin from $WSRC $(date +%T)"
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash -c "mkdir -p /tmp/tn-bin && cp '$WSRC' /tmp/tn-bin/lci && chmod +x /tmp/tn-bin/lci && /tmp/tn-bin/lci version"
python -c "import sys; sys.argv=['x']; sys.path.insert(0,'findings'); import tn_tool; tn_tool.mem_gate()"
echo "=== seed $(date +%T)"
MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/tn_wsl_misc.sh vmseed /mnt/d/Coding/lci-difftest
echo "=== vm wsl $(date +%T)"
TN_FORCE=1 TN_SUFFIX=-vm python findings/tn_tool.py --tag vm wsl vm-nodefork2 vm-noderun
echo "CHAIN3-DONE $(date +%T)"
