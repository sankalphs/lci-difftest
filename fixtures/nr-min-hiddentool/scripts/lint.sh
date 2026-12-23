#!/bin/bash
# lint.sh: used by the Makefile, the pre-commit hook and CI
if command -v shellcheck > /dev/null; then
  shellcheck scripts/*.sh
else
  echo "shellcheck is not installed, skipped"
fi
