#!/usr/bin/env bash
# Print INFO lines of the writer leg of wc-st-* in WSL.
export PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
for d in "$HOME"/difftest-work/fx_wc-st-*; do
  echo "== $d"
  (cd "$d" && lci logs state.yml/writer --leg 0 --step 3 --tail 0 2>&1 | grep INFO)
done
