#!/bin/bash
for d in pkgs/*/; do . "$d/pkg.txt" 2>/dev/null; echo "$(basename "$d") $license"; done
