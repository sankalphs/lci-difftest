#!/bin/bash
# TM: env for the lci main build (4b225af1) in WSL, then run the given command.
# Usage: MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/tm_wsl.sh <cmd> [args...]
S=/var/tmp/tm-state
[ -x /tmp/tm-bin/lci ] || { mkdir -p /tmp/tm-bin && cp ${WTEMP:?set WTEMP to the Windows TEMP as a /mnt/c path}/tm-bin/lci-linux /tmp/tm-bin/lci && chmod +x /tmp/tm-bin/lci; }
export PATH="/tmp/tm-bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mkdir -p $S/state $S/tools $S/actions /var/tmp/tm-seq
if [ ! -d $S/tools/node/24.23.0 ] && [ -d "$HOME/.cache/lci/toolcache/node/24.23.0" ]; then
  mkdir -p $S/tools/node && cp -a "$HOME/.cache/lci/toolcache/node/24.23.0" $S/tools/node/ && touch $S/tools/node/24.23.0.complete
fi
cd /var/tmp/tm-seq || exit 1
lci version | head -1
"$@"
