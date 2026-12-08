#!/bin/bash
# Run findings/wu_slot.py local <name> linux in WSL (clean PATH, native fs work dir).
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export DIFFTEST_WORK="$HOME/difftest-work"
mkdir -p "$DIFFTEST_WORK"
cd ~ || exit 1
python3 /mnt/d/Coding/lci-difftest/findings/wu_slot.py local "$1" "${2:-linux}"
