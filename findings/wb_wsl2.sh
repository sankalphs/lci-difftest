#!/bin/bash
# WB: tag findings 7-8 and run_id (9) on WSL. Usage: wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/wb_wsl2.sh
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
T=/mnt/d/Coding/lci-difftest/findings/wb_tool.py
W="$HOME/wbwork"
mkdir -p "$W"
cd "$W" || exit 1
python3 "$T" lci "$W" wb-tag t1moved --fresh --ref wb-t1 -- --tag wb-t1 --workflow wb-tag-ctx.yml --job ctx
python3 "$T" lci "$W" wb-tag disp-t5 --ref wb-t5 -- --event workflow_dispatch --workflow wb-tag-disp.yml --inputs '{"dry_run":false}'
python3 "$T" lci "$W" wb-tag disp-t5tag -- --event workflow_dispatch --tag wb-t5 --workflow wb-tag-disp.yml --inputs '{"dry_run":false}'
python3 "$T" lci "$W" wb-runid a1 --fresh --
python3 "$T" lci "$W" wb-runid a2-failed -- --rerun last --failed
