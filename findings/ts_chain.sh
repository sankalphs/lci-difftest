#!/bin/bash
# TS: rest of the checks after the server restart (one lci run at a time). Log: findings/out_ts_b4.log
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
python findings/ts_tool.py wsl uq-coiso uq-black
python findings/ts_tool.py both uq-node uq-node7b us-min-hexfloat2 ux-nodepath uz-vars uv-bun uv-black uv-min-blackenc2
bash findings/ts_after.sh reuse yv uy home vardup xk
echo "=== ts_chain done"
