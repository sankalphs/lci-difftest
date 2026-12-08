#!/usr/bin/env bash
# wc_linux2.sh <fixture> <args...>: run the harness Linux leg twice in ONE WSL session
# (WSL may wipe /tmp, and with it lci-slots, between sessions). Writes linux.json (run 2)
# and linux.run1.json.
set -u
fx="$1"; shift
export PATH=$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export DIFFTEST_WORK=$HOME/difftest-work
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
R=/mnt/d/Coding/lci-difftest
meta=$R/out/$fx/meta.json
branch=$(python3 -c "import json;print(json.load(open('$meta'))['branch'])")
sha=$(python3 -c "import json;print(json.load(open('$meta'))['sha'])")
cd ~
echo "uptime: $(cat /proc/uptime)"; df -h /tmp | tail -1
python3 $R/harness/local.py https://github.com/sankalphs/lci-difftest.git "$branch" "$sha" $R/out/$fx/linux.run1.json "$@"
ls -d /tmp/lci-slots/*/w/wc-* 2>/dev/null
python3 $R/harness/local.py https://github.com/sankalphs/lci-difftest.git "$branch" "$sha" $R/out/$fx/linux.json "$@"
if [ "${WC_RUN3:-}" = 1 ]; then
  python3 $R/harness/local.py https://github.com/sankalphs/lci-difftest.git "$branch" "$sha" $R/out/$fx/linux.run3.json "$@"
  ls -la /tmp/lci-slots/*/ /tmp/lci-slots/*/w
fi
echo "uptime: $(cat /proc/uptime)"
