#!/bin/sh
# Print build flags of the installed library.
here=$(cd "$(dirname "$0")/.." && pwd)
case "$1" in
  --version) sed -n 's/.*RING_VERSION "\(.*\)"/\1/p' "$here/include/ring.h" ;;
  --libs) echo "-L$here/lib -lring" ;;
  --cflags) echo "-I$here/include" ;;
  *) echo "usage: ring-config --version|--libs|--cflags" >&2; exit 64 ;;
esac
