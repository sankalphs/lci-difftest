#!/bin/sh -l

echo "Hello $1"
[ -n "$1" ] || { echo "::error::nobody"; exit 78; }
echo "DIFF::who=$1|$INPUT_WHO_TO_GREET|$(env | grep -c 'INPUT_WHO-TO-GREET=Mona')"
echo "time=T" >> $GITHUB_OUTPUT
