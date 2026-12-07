#!/bin/sh
# usage: xt_wsl_log.sh <workdir> <job> <step numbers...>: print lci step logs of the newest run (no debug lines)
w="$1"; j="$2"; shift 2
run=$(ls -d "$w"/.git/lci/runs/*/ | tail -1)
for s in "$@"; do
  echo "== step $s"
  grep -v '::debug::' "$run/ci.yml/$j/0/$s.log" | tail -25
done
