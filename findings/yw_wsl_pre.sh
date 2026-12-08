#!/bin/bash
# YW: per-file lci runs in WSL. Usage: bash yw_wsl_pre.sh <fixture> <out-name> [glob]
set -u
export PATH="$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
R=/mnt/d/Coding/lci-difftest
mkdir -p "$HOME/yw-pre/src"
rm -rf "$HOME/yw-pre/src/$1"
cp -r "$R/fixtures/$1" "$HOME/yw-pre/src/$1"
cd "$HOME/yw-pre"
python3 "$R/findings/yw_pre.py" "$HOME/yw-pre/src/$1" "$R/out/yw-pre/$2" perfile "${3:-*}"
rm -rf "$HOME/yw-pre/src/$1"
