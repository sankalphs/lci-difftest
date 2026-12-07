#!/bin/sh
# XR: publish fixtures, run lci per file on Windows and WSL, collect GitHub. Usage: sh findings/xr_run.sh <fx>...
cd /d/Coding/lci-difftest || exit 1
for fx in "$@"; do python harness/difftest.py publish "$fx" || exit 1; done
for fx in "$@"; do python findings/xk_tool.py local "$fx" windows all; done
for fx in "$@"; do python findings/xk_tool.py wsl "$fx" all; done
for fx in "$@"; do python findings/xk_tool.py gh "$fx"; done
echo XR_RUN_DONE
