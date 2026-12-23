#!/usr/bin/env bash
set -euo pipefail
mkdir -p dist
tar --sort=name --mtime=@0 --owner=0 --group=0 -cf "dist/shop-$1.tar" shop
echo "dist/shop-$1.tar" >> "$GITHUB_ARTIFACTS"
