#!/bin/bash
# Usage (in WSL): y_wsl_plan.sh <fixture dir> <workflow file>...
# lci plan per workflow file (plus called*.yml) in a temp repo; prints file, exit, error message.
set -u
src=$1; shift
for f in "$@"; do
  d=$(mktemp -d)
  cp -r "$src/." "$d"
  find "$d/.github/workflows" -type f ! -name "$f" ! -name 'called*' -delete
  git -C "$d" init -q -b fx/y && git -C "$d" add -A && git -C "$d" -c user.name=x -c user.email=x@x commit -qm x
  out=$(cd "$d" && ~/.local/bin/lci plan --json --os-policy all)
  echo "$f exit=$? $(echo "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("error") or {}).get("message",""))')"
  rm -rf "$d"
done
