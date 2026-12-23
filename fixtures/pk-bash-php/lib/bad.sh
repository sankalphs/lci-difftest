#!/bin/bash
# Planted shellcheck errors: SC2086, SC2046, SC2154
for f in $(ls *.txt); do
  rm $f
done
echo $undefined_var
