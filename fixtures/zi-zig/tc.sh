#!/usr/bin/env bash
# usage: bash tc.sh <label> <tool dir name in the tool cache> <exe> <version dir>
# Prints the shape of a tool-cache install (no absolute paths).
label=$1 tool=$2 exe=$3 ver=$4
norm() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s\n' "$1"; fi; }
if [ -n "$RUNNER_TOOL_CACHE" ]; then echo "DIFF::$label.tc_set=yes"; else echo "DIFF::$label.tc_set=no"; fi
tc=$(norm "$RUNNER_TOOL_CACHE")
p=$(command -v "$exe" || true)
[ -n "$p" ] && p=$(norm "$p")
case "$p" in
  "$tc"/*) echo "DIFF::$label.exe_in_tc=yes"; echo "DIFF::$label.exe_rel=${p#"$tc"/}" ;;
  "") echo "DIFF::$label.exe_in_tc=missing" ;;
  *) echo "DIFF::$label.exe_in_tc=no" ;;
esac
if [ -d "$tc/$tool/$ver" ]; then
  echo "DIFF::$label.ver_dir=$(ls -A "$tc/$tool/$ver" | sort | tr '\n' ',')"
  for f in "$tc/$tool/$ver"/*.complete; do
    [ -f "$f" ] && echo "DIFF::$label.complete_bytes=$(wc -c < "$f" | tr -d ' ')"
  done
else
  echo "DIFF::$label.ver_dir=absent"
fi
# PATH entries that name the tool (count; #124 dup is known)
n=$(printf '%s\n' "$PATH" | tr ':;' '\n\n' | grep -ci "/$tool" || true)
echo "DIFF::$label.path_entries=$n"
