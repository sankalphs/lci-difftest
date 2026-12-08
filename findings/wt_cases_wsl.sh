#!/bin/bash
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
cd /tmp && python3 /mnt/d/Coding/lci-difftest/findings/wt_cases.py lci "$HOME/.local/bin/lci"
