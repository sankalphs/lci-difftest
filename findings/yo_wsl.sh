#!/usr/bin/env bash
# WSL wrapper: clean PATH like the harness, then yo_hand.sh with WSL paths.
# Usage (from Windows): wsl -d Ubuntu-26.04 --cd ~ -e bash /mnt/d/Coding/lci-difftest/findings/yo_wsl.sh <fixture> <policy>... [-- args]
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
fx="$1"; shift
mkdir -p "$HOME/yo-scratch"
exec bash /mnt/d/Coding/lci-difftest/findings/yo_hand.sh "/mnt/d/Coding/lci-difftest/fixtures/$fx" "$HOME/yo-scratch" "$HOME/yo-scratch/out-lin-$fx" "$@"
