#!/bin/bash
# TR: WSL wrapper for tr_tag.sh with the main Linux build and private state.
[ -x /tmp/tr-bin/lci ] || { mkdir -p /tmp/tr-bin && cp "$(wslpath "$(cmd.exe /c 'echo %TEMP%' 2>/dev/null | tr -d '\r')")/tr-bin/lci-linux" /tmp/tr-bin/lci && chmod +x /tmp/tr-bin/lci; } || exit 1
export PATH=$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
S=/var/tmp/tr-state
export LCI_STATE_DIR=$S/state LCI_TOOL_CACHE=$S/tools LCI_ACTIONS_DIR=$S/actions
mkdir -p "$LCI_STATE_DIR" "$LCI_TOOL_CACHE" "$LCI_ACTIONS_DIR"
cd /tmp || exit 1
bash /mnt/d/Coding/lci-difftest/findings/tr_tag.sh /tmp/tr-tag /tmp/tr-bin/lci
