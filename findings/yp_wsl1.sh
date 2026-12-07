#!/usr/bin/env bash
# WSL wrapper for yp_1_ignored.sh (Linux filesystem, not /mnt, not $HOME itself).
set -u
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
mkdir -p "$HOME/yp-scratch/yp"
"$HOME/.local/bin/lci" version
bash /mnt/d/Coding/lci-difftest/findings/yp_1_ignored.sh "$HOME/yp-scratch/yp"
