#!/bin/bash
r=0; for f in $(grep -rhoP 'href="\K[^"]+' "$1"); do [ -e "$1/$f" ] || { echo "::warning file=$1/index.html,line=1::dead link $f"; r=1; }; done; exit $r
