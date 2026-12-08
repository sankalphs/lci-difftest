#!/bin/bash
# WB: rerun findings 1-6 on WSL (native fs). Usage: wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/wb_wsl1.sh
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
T=/mnt/d/Coding/lci-difftest/findings/wb_tool.py
W="$HOME/wbwork"
mkdir -p "$W"
cd "$W" || exit 1
python3 "$T" lci "$W" wb-rerun a1 --fresh --
python3 "$T" lci "$W" wb-rerun a2-failed -- --rerun last --failed
python3 "$T" lci "$W" wb-disp d1 --fresh -- --workflow wb-disp.yml --event workflow_dispatch --inputs '{"req":"hello","dry_run":false}'
python3 "$T" lci "$W" wb-disp d2-failed -- --rerun last --failed
python3 "$T" lci "$W" wb-disp e1 -- --workflow wb-disp2.yml --event workflow_dispatch --inputs '{"dry_run":false,"note":"given"}'
python3 "$T" lci "$W" wb-disp e3-full-wf -- --rerun last --workflow wb-disp2.yml
python3 "$T" lci "$W" wb-disp j1 -- --event workflow_dispatch --job wb-disp2.yml/release --inputs '{"dry_run":false}'
