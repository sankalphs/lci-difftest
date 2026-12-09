#!/bin/bash
# TM batch 2: Windows-only, isolate, multi-commit and two-run fixtures with lci main 4b225af1 (findings/tm_tool.py).
cd /d/Coding/lci-difftest || exit 1
T=findings/tm_tool.py
python -u $T win yy-min-cmdline wg-min-rootedver wl-min-caselca wg-min-copathcase
python -u $T wsl wl-min-notdir
python -u $T both wg-min-isocache wk-pc wk-min-cone wu-min-eolnorm-iso yu-min-legacy yu-min-cut2 we-min-c21 we-min-orphan wk-min-before wq-min-rs wc-st-shared wc-st-iso
python -u $T win wu-long2 -- --isolate
# two runs of the same leg (same clone path, same slot)
python -u $T both wc-min-rw
python -u $T --tag r2 both wc-min-rw
python -u $T wsl wc-ro
python -u $T --tag r2 wsl wc-ro
# --secret NAME reads a dummy value from the environment (17 chars, as the GitHub secret)
WH_TOK=dummy-value-17chr WSLENV=WH_TOK/u python -u $T both wh-min-envleak
echo BATCH2-END
