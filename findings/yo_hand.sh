#!/usr/bin/env bash
# Run a fixture by hand with several --os-policy values in a scratch git repo (no remote).
# Usage: yo_hand.sh <fixture_dir> <scratch_base> <out_prefix> <policy>... [-- extra lci args]
# Writes <out_prefix>-<policy>.json and prints a summary per policy (findings/yo_sum.py).
set -u
fx="$1"; base="$2"; outp="$3"; shift 3
pols=(); extra=()
while [ $# -gt 0 ]; do
  if [ "$1" = "--" ]; then shift; extra=("$@"); break; fi
  pols+=("$1"); shift
done
name=$(basename "$fx")
here=$(cd "$(dirname "$0")" && pwd)
py=python3; case "$(uname -s)" in MINGW*|MSYS*) py=python;; esac
for pol in "${pols[@]}"; do
  d="$base/$name-$pol"
  rm -rf "$d"; mkdir -p "$d"
  cp -r "$fx/." "$d/"
  rm -f "$d/difftest.json"
  (cd "$d" && git init -q -b "fx/$name" && git -c core.autocrlf=false add -A && git -c core.autocrlf=false -c user.name=yo -c user.email=yo@example.invalid commit -q -m fx) || exit 1
  out="$outp-$pol.json"
  (cd "$d" && lci run --json --no-cache --parallel 2 --os-policy "$pol" ${extra[@]+"${extra[@]}"} > "$out" 2>"$out.err"); rc=$?
  echo "== $name policy=$pol"
  "$py" "$here/yo_sum.py" "$out" "$rc"
  (cd "$d" && lci status --json --local 2>/dev/null | "$py" -c 'import json,sys; d=json.load(sys.stdin); r=d.get("result") or {}; print("status guard", json.dumps(r.get("guard"))[:300])')
done
