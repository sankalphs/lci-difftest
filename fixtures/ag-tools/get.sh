#!/bin/sh
# get.sh <name> <url> [file in the archive]: put a tool into $RUNNER_TEMP/bin
set -eu
mkdir -p "$RUNNER_TEMP/bin" "$RUNNER_TEMP/dl"
f=$RUNNER_TEMP/dl/$1
curl -fsSL --retry 3 -o "$f" "$2"
if [ $# -gt 2 ]; then mkdir "$f.d"; tar xzf "$f" -C "$f.d"; cp "$f.d/$3" "$RUNNER_TEMP/bin/$1"; else cp "$f" "$RUNNER_TEMP/bin/$1"; fi
chmod +x "$RUNNER_TEMP/bin/$1"; rm -r "$RUNNER_TEMP/dl"
echo "$RUNNER_TEMP/bin" >> "$GITHUB_PATH"
