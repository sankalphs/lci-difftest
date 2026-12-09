#!/bin/bash
# TN (WSL): does npm ci reuse hit inside one run (two npm ci steps after setup-node)? main and 5b2d0a9.
D=/mnt/d/Coding/lci-difftest
F=$D/findings
export TN_CACHE=1
show() {
  local r; r=$(ls -t "$1/state/runs" | head -1)
  echo "-- $2 run $r"
  for f in "$1/state/runs/$r"/ci.yml/twice/0/*.log; do grep -HE "lci|added|DIFF|notice" "$f" | sed "s#^$1/state/runs/##; s#/home/[^/ ]*#~#g" | cut -c1-220; done
}
bash $F/tn_local.sh /tmp/tn-bin/lci /var/tmp/tn-state $D/fixtures/tn-reuse /var/tmp/tn-work/reuse $F/out_tn_reuse_main.json
show /var/tmp/tn-state main
bash $F/tn_local.sh "$HOME/.local/bin/lci" /var/tmp/tn-state-base $D/fixtures/tn-reuse /var/tmp/tn-work-base/reuse $F/out_tn_reuse_base.json
show /var/tmp/tn-state-base base
