#!/bin/bash
# WSL side of the #211 cross-lock check. Usage: tq_xl_wsl.sh clone|run <mnt-dir> <out>
set -u
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
export LCI_ACTIONS_DIR=/var/tmp/tq-state/actions LCI_TOOL_CACHE=/var/tmp/tq-state/tools
mode=$1; dir=$2; out=${3:-/dev/null}
case $mode in
clone)
  rm -rf "$dir"
  git clone -q -b fx/xe-min-crosslock https://github.com/sankalphs/lci-difftest "$dir" || exit 1
  git -C "$dir" log --oneline -1 ;;
run)
  cd "$dir" || exit 1
  ${TQ_WSL_LCI:-/tmp/tq-bin/lci} run --json --os-policy strict --no-cache --parallel 1 --job lin > "$out" 2>"$out.err"
  echo "wsl rc=$?" ;;
esac
