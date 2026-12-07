#!/usr/bin/env bash
# Run yp_cases.sh in WSL on the Linux filesystem (not /mnt, not $HOME itself).
# Usage (from Windows): wsl -d Ubuntu-26.04 -- bash /mnt/d/Coding/lci-difftest/findings/yp_wsl.sh <case>...
set -u
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
BASE="$HOME/yp-scratch/yp"
mkdir -p "$BASE"
"$HOME/.local/bin/lci" version
bash /mnt/d/Coding/lci-difftest/findings/yp_cases.sh "$BASE" "$@"
