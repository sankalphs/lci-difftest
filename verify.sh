#!/bin/bash
while read -r n v; do [ "$(cat "vendor/$n")" = "$v" ] || { echo "$n: want $v"; exit 5; }; done < deps.txt
cmp deps.txt meta/list
