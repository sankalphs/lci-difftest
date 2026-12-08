#!/usr/bin/env bash
# usage: bash vd.sh <label> [exe]   Prints DIFF markers about the deno on PATH (no absolute paths).
label=$1 exe=${2:-deno}
norm() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }
tc=$(norm "$RUNNER_TOOL_CACHE")
p=$(command -v "$exe" || true)
[ -n "$p" ] && p=$(norm "$p")
case "$p" in
  "$tc"/*) r=${p#"$tc"/}; r=${r%.exe}; r=${r%.EXE}; echo "DIFF::$label.exe_rel=$r" ;;
  "") echo "DIFF::$label.exe_rel=missing" ;;
  *) echo "DIFF::$label.exe_rel=outside" ;;
esac
if [ -n "$p" ]; then
  v=$("$exe" --version 2>&1 | head -1 | cut -d' ' -f1-2 | tr -d '\r')
  echo "DIFF::$label.version=$v"
fi
