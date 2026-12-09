#!/bin/bash
# TN: WSL env for lci MAIN (private dirs). Usage: uo_wsl.sh <command...>
SRC=/mnt/c/Users/$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')/AppData/Local/Temp/tn-bin/lci-linux
[ -x /tmp/tn-bin/lci ] || { mkdir -p /tmp/tn-bin && cp "$SRC" /tmp/tn-bin/lci && chmod +x /tmp/tn-bin/lci; }
export PATH="/tmp/tn-bin:$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LCI=/tmp/tn-bin/lci S=/var/tmp/tn-state
export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions
mkdir -p $S/state $S/tools $S/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd /var/tmp
"$@"
