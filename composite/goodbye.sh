#!/bin/sh
echo "DIFF::bye${1}=$(basename "$(dirname "$0")")"
[ -z "$1" ] || exit 11
