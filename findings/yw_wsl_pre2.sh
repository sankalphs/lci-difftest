#!/bin/bash
# YW: per-file lci runs in WSL from a source dir. Usage: bash yw_wsl_pre2.sh <src-dir-under-repo> <out-name>
set -u
export PATH="$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
R=/mnt/d/Coding/lci-difftest
mkdir -p "$HOME/yw-pre/src"
rm -rf "$HOME/yw-pre/src/x"
cp -r "$R/$1" "$HOME/yw-pre/src/x"
cd "$HOME/yw-pre"
python3 "$R/findings/yw_pre.py" "$HOME/yw-pre/src/x" "$R/out/yw-pre/$2" perfile
rm -rf "$HOME/yw-pre/src/x"
