#!/bin/bash
# YI: run yi_nofetch.sh in WSL (lci at ~/.local/bin, clean PATH). Called by: wsl -d Ubuntu-26.04 -e bash /mnt/d/Coding/lci-difftest/findings/yi_wsl.sh
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export D=/mnt/d/Coding/lci-difftest
W="$HOME/difftest-work/yi-nofetch"
mkdir -p "$W"
cd "$W" || exit 1
lci version
sh "$D/findings/yi_nofetch.sh" "$W" "yi-min-unmerged 30" "yi-min-merged 29"
