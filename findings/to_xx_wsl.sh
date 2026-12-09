#!/usr/bin/env bash
# TO: run findings/to_xx.sh in WSL with the main Linux build (private state). Usage: to_xx_wsl.sh <part> <out.log>
[ -x /tmp/to-bin/lci ] || { mkdir -p /tmp/to-bin && cp "$(wslpath 'C:\Users')"/*/AppData/Local/Temp/to-bin/lci-linux /tmp/to-bin/lci && chmod +x /tmp/to-bin/lci; }
export LCI_STATE_DIR=/var/tmp/to-state/xx-s LCI_ACTIONS_DIR=/var/tmp/to-state/xx-a
mkdir -p "$LCI_STATE_DIR" "$LCI_ACTIONS_DIR"
export PATH=/tmp/to-bin:/usr/local/bin:/usr/bin:/bin
cd ~ || exit 1
/tmp/to-bin/lci version > "$2" 2>&1
bash /mnt/d/Coding/lci-difftest/findings/to_xx.sh /tmp/to-bin/lci "$1" >> "$2" 2>&1
