#!/usr/bin/env bash
# TO: WSL wrapper for to_yp1.sh with the lci MAIN build and private state (/var/tmp, not ~).
set -u
[ -x /tmp/to-bin/lci ] || { mkdir -p /tmp/to-bin && cp /mnt/c/Users/*/AppData/Local/Temp/to-bin/lci-linux /tmp/to-bin/lci && chmod +x /tmp/to-bin/lci; }
export PATH="/usr/local/bin:/usr/bin:/bin" LCI=/tmp/to-bin/lci
export LCI_STATE_DIR=/var/tmp/to-state/yp/state LCI_ACTIONS_DIR=/var/tmp/to-state/yp/actions LCI_TOOL_CACHE=/var/tmp/to-state/tools
mkdir -p /var/tmp/to-yp "$LCI_STATE_DIR" "$LCI_ACTIONS_DIR"
"$LCI" version
bash /mnt/d/Coding/lci-difftest/findings/to_yp1.sh /var/tmp/to-yp
rm -rf /var/tmp/to-yp
