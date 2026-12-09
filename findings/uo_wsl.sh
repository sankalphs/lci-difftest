#!/bin/bash
# UO: WSL env for lci MAIN (private dirs). Usage: uo_wsl.sh <command...>
SRC=/mnt/c/Users/$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')/AppData/Local/Temp/uo-bin/lci-linux
[ -x /tmp/uo-bin/lci ] || { mkdir -p /tmp/uo-bin && cp "$SRC" /tmp/uo-bin/lci && chmod +x /tmp/uo-bin/lci; }
export PATH="/tmp/uo-bin:$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LCI=/tmp/uo-bin/lci S=/var/tmp/uo-state
export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions
mkdir -p $S/state $S/tools $S/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd /var/tmp
"$@"
