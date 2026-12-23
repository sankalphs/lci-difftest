#!/usr/bin/env bash
set -eu
echo "files $(git ls-files | wc -l) untracked $(git ls-files -o --exclude-standard | wc -l)"
