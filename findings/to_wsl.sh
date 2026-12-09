#!/bin/bash
# TO: WSL env for lci MAIN (private dirs). Usage: to_wsl.sh <command...>
SRC=/mnt/c/Users/$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')/AppData/Local/Temp/to-bin/lci-linux
[ -x /tmp/to-bin/lci ] || { mkdir -p /tmp/to-bin && cp "$SRC" /tmp/to-bin/lci && chmod +x /tmp/to-bin/lci; }
export PATH="/tmp/to-bin:$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LCI=/tmp/to-bin/lci S=/var/tmp/to-state
export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions
mkdir -p $S/state $S/tools $S/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd /var/tmp
"$@"
