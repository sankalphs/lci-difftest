#!/bin/bash
# config/prices.json is no "data" of the target
grep -q ": 3" "$(dirname "$(readlink -f "$0")")/../config/prices.json"
