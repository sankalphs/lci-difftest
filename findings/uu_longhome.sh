#!/bin/bash
# Runs the host Git launcher (bin\bash.exe) with HOME of several lengths and prints PATH entry 3.
for n in 250 252 253 254 255 256 257 258 259 260 300; do
  a=$(printf 'a%.0s' $(seq 1 $((n-3))))
  h='C:\'"$a"
  printf '%s: ' "$n"
  env HOME="$h" "/c/Program Files/Git/bin/bash.exe" --noprofile --norc -c 'echo "$PATH" | tr : "\n" | sed -n 3p | sed "s/aaaa*/A+/"'
done
