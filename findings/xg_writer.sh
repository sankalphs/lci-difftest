#!/usr/bin/env bash
# Background writer: after $1 s write "ok" into state.txt, after $2 s more restore it.
# The tree is clean before and after; only the middle of the run sees the edit.
set -u
sleep "$1"
printf 'ok\n' > state.txt
echo "writer: wrote ok at $(date +%T)"
sleep "$2"
git checkout -q -- state.txt
echo "writer: restored at $(date +%T); status: [$(git status --porcelain)]"
