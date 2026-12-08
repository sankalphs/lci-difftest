#!/usr/bin/env bash
# wc_logs.sh <fixture> <job> <leg> <step>: print a step log of the last WSL harness run.
export PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
d=$(ls -d "$HOME"/difftest-work/fx_"$1"-* | head -1)
cd "$d" && lci logs "$2" --leg "$3" --step "$4" --tail 0 2>&1 | tail -40
ls -la /tmp/lci-slots/*/ 2>/dev/null | head -30
