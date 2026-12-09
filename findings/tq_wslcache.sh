#!/bin/bash
# TQ: run a cache driver in WSL with the main build and private state.
# Usage: tq_wslcache.sh <mnt path of %TEMP%/tq-bin/lci-linux> <driver.py> <scenario>...
set -u
[ -x /tmp/tq-bin/lci ] || { mkdir -p /tmp/tq-bin && cp "$1" /tmp/tq-bin/lci && chmod +x /tmp/tq-bin/lci; } || exit 1
shift
export PATH=/tmp/tq-bin:/usr/local/bin:/usr/bin:/bin
export LCI_STATE_DIR=/var/tmp/tq-state/state LCI_TOOL_CACHE=/var/tmp/tq-state/tools LCI_ACTIONS_DIR=/var/tmp/tq-state/actions
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd /mnt/d/Coding/lci-difftest || exit 1
lci version | cut -c1-60
D=$1; shift
python3 "findings/$D" /var/tmp/tq-cache "$@"
rc=$?
rm -rf /var/tmp/tq-cache
exit $rc
