#!/usr/bin/env bash
# Put GOPATH, GOMODCACHE and GOCACHE under RUNNER_TEMP for the later steps.
set -eu
t="$RUNNER_TEMP"
{
  echo "GOPATH=$t/wxgp"
  echo "GOMODCACHE=$t/wxmod"
  echo "GOCACHE=$t/wxcache"
} >> "$GITHUB_ENV"
