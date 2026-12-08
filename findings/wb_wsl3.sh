#!/bin/bash
# WB minimal fixtures on WSL. Usage: wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/wb_wsl3.sh
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
mkdir -p "$HOME/wbwork"
cd "$HOME/wbwork" || exit 1
python3 /mnt/d/Coding/lci-difftest/findings/wb_min.py "$HOME/wbwork"
