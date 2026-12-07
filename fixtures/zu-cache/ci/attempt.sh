#!/usr/bin/env bash
# Fails on a rerun: the release step must not run twice.
echo "DIFF::attempt_script=$GITHUB_RUN_ATTEMPT"
test "$GITHUB_RUN_ATTEMPT" = 1
