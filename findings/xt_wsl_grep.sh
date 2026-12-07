#!/bin/sh
# usage: xt_wsl_grep.sh <workdir> <job> <step> <regex>: grep -B10 the lci step log (with debug lines) of the newest run
w="$1"; j="$2"; s="$3"; re="$4"
run=$(ls -d "$w"/.git/lci/runs/*/ | tail -1)
echo "run: $run"
grep -n -B10 -- "$re" "$run/ci.yml/$j/0/$s.log" | cut -c1-220
