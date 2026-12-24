#!/bin/bash
# fetches what is missing, as a package manager does
mkdir -p vendor meta
while read -r n v; do [ -e "vendor/$n" ] || echo "$v" > "vendor/$n"; done < deps.txt
cp deps.txt meta/list
