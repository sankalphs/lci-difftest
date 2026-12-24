#!/bin/sh
echo "DIFF::d_$K=$(basename "$0") $(tr '\0' '\n' < /proc/self/environ | grep '^INPUT\|^MY VAR\|^A\.B\|^E=\|^ü' | sort | base64 | tr -d '\n')"
