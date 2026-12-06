#!/usr/bin/env bash
# usage: probe.sh <outcome> <python-version output> <python-path output> <lo> <hi>
outcome="$1"; out="$2"; pp="$3"; lo="$4"; hi="$5"
echo "DIFF::outcome=$outcome"
echo "DIFF::out_shape=$(printf '%s' "$out" | sed -E 's/[0-9]+/N/g')"
echo "DIFF::path_out_set=$([ -n "$pp" ] && echo yes || echo no)"
[ "$outcome" = success ] || exit 0
echo "DIFF::path_py_is_out=$(python -c 'import sys;print("%d.%d.%d" % sys.version_info[:3] == sys.argv[1])' "$out")"
echo "DIFF::in_range=$(python -c 'import sys;t=lambda s:tuple(map(int,s.split(".")));print(t(sys.argv[1])<=sys.version_info[:2]<t(sys.argv[2]))' "$lo" "$hi")"
if [ -n "$pp" ]; then
  echo "DIFF::pathout_is_path_py=$(python -c 'import os,sys;print(os.path.samefile(sys.argv[1], sys.executable))' "$pp")"
fi
mm=$(python -c 'import sys;print("%d.%d" % sys.version_info[:2])')
pipmm=$(pip --version 2>/dev/null | sed -nE 's/.*\(python ([0-9]+\.[0-9]+)\).*/\1/p')
echo "DIFF::pip_cmd_same_py=$([ "$pipmm" = "$mm" ] && echo yes || echo "no")"
echo "DIFF::pythonLocation=${pythonLocation:+set}"
echo "DIFF::python2_root=${Python2_ROOT_DIR:+set}"
echo "DIFF::roots_equal=$([ "$pythonLocation" = "$Python_ROOT_DIR" ] && [ "$pythonLocation" = "$Python3_ROOT_DIR" ] && echo yes || echo no)"
case "$PKG_CONFIG_PATH" in
  '') echo "DIFF::pkgcfg=unset" ;;
  "$pythonLocation/lib/pkgconfig") echo "DIFF::pkgcfg=loc/lib/pkgconfig" ;;
  *) echo "DIFF::pkgcfg=other" ;;
esac
loc=$(cygpath -u "$pythonLocation" 2>/dev/null || printf '%s' "$pythonLocation")
if [ -x "$loc/bin/python" ] || [ -f "$loc/python.exe" ]; then echo "DIFF::loc_has_python=yes"; else echo "DIFF::loc_has_python=no"; fi
