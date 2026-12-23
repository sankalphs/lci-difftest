#!/bin/sh
out=$(./menu)
echo "$out"
case "$out" in *" 6") ;; *) echo "wrong sum"; exit 1 ;; esac
