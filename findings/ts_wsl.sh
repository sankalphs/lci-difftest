#!/bin/bash
# TS: WSL env for lci MAIN be10d2c9 (private state/actions dirs, shared tool cache). Usage: ts_wsl.sh <command...>
SRC=/mnt/c/Users/$(cmd.exe /c 'echo %USERNAME%' 2>/dev/null | tr -d '\r')/AppData/Local/Temp/ts-bin/lci-linux
[ -x /tmp/ts-bin/lci ] || { mkdir -p /tmp/ts-bin && cp "$SRC" /tmp/ts-bin/lci && chmod +x /tmp/ts-bin/lci; }
export PATH="/tmp/ts-bin:$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LCI=${TS_LCI:-/tmp/ts-bin/lci} S=/var/tmp/ts-state
export LCI_STATE_DIR=$S/state LCI_ACTIONS_DIR=$S/actions
mkdir -p $S/state $S/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd /var/tmp || exit 1
"$@"
