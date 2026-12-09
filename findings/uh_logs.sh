#!/bin/bash
# UH helper: print lci step logs in a WSL work clone.
# usage: uh_logs.sh <work-dir> <job> <leg> <step> [tail]
export PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin
cd "$1" || exit 1
lci logs "$2" --leg "$3" --step "$4" --tail "${5:-60}" 2>&1 | sed 's/\x1b\[[0-9;]*m//g' | cut -c1-300
