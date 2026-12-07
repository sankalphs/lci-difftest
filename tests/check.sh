#!/usr/bin/env bash
# Planted bug: input 2 is "broken".
v="$1"
if [ "$v" = 2 ]; then
  echo "check: value $v is broken" >&2
  exit 1
fi
echo "check: value $v ok"
