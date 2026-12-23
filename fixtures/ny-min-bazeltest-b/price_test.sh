#!/bin/bash
# prices.csv is missing in data = [...] of the BUILD file
src=$(dirname "$(readlink -f "$0")")
grep -q "^soup,4$" "$src/prices.csv" || { echo "wrong price"; exit 1; }
