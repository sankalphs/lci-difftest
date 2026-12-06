#!/usr/bin/env bash
set -euo pipefail
case "$1" in
  unit)
    echo "12 passed"
    ;;
  lint)
    echo "src/app.py:3:1: E999 planted lint error"
    exit 2
    ;;
  nightly-deps)
    echo "::warning title=nightly::dependency resolution failed (expected)"
    exit 1
    ;;
  step-timeout)
    echo "ok, the next step times out"
    ;;
  *)
    echo "unknown suite $1" >&2
    exit 64
    ;;
esac
