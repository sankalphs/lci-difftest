#!/bin/bash
# UO: finding 1 repro on main with a FRESH state dir and a fresh clone (run 1 executes npm ci).
H=$(cd "$(dirname "$0")" && pwd)
export LCI_STATE_DIR=/var/tmp/uo-state/state-fresh
rm -rf "$LCI_STATE_DIR" /var/tmp/uo-twice-c
mkdir -p "$LCI_STATE_DIR"
git clone -q --branch fx/vz-hk https://github.com/sankalphs/lci-difftest /var/tmp/uo-twice-c || exit 1
"$LCI" version
bash "$H/uo_twice.sh" /var/tmp/uo-twice-c python3
