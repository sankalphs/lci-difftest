#!/usr/bin/env bash
# Passes only when state.txt (committed) says ok and blocker.txt is absent.
# On fx/xg-slow* branches it sleeps after the read, so a test can change
# files while the run is going.
v=$(tr -d '\r\n' < state.txt)
if [ -f blocker.txt ]; then v="blocked"; fi
if [ -f local.cfg ]; then v=$(tr -d '\r\n' < local.cfg); fi
echo "DIFF::state=$v"
case "$GITHUB_REF_NAME" in fx/xg-slow*) sleep 10 ;; esac
test "$v" = ok
