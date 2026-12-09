#!/bin/bash
# UH helper: list paths under $HOME newer than the marker (WSL), minus known lci/harness dirs.
find "$HOME" -maxdepth 4 -newer /var/tmp/uh-marker \
  -not -path "$HOME/difftest-work*" -not -path "$HOME/.cache/lci*" -not -path "$HOME/.local/state/lci*" \
  -not -path "$HOME/.config/lci*" -not -path "$HOME/.bash_history" 2>/dev/null | head -40
