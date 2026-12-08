#!/bin/bash
# WT: run findings/wt_wr.py in WSL on a fresh clone of fx/wt-wr (native fs). Usage: bash wt_wr_wsl.sh <out log>
set -u
out="$1"; br="${2:-fx/wt-wr}"; tag="${3:-wt-v1}"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
d=/tmp/wt_wr
rm -rf "$d"; mkdir -p "$d"
git clone -q -b "$br" https://github.com/sankalphs/lci-difftest "$d/lin"
python3 /mnt/d/Coding/lci-difftest/findings/wt_wr.py "$d/lin" "$HOME/.local/bin/lci" "$tag" > "$out" 2>&1
echo "exit=$?"
cp "$d/wt_wr_result.json" /mnt/d/Coding/lci-difftest/findings/wt_wr_result_linux_${tag}.json
rm -rf "$d"
