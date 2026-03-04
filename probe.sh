#!/usr/bin/env bash
# Print the submodule state as DIFF markers. $1 = marker prefix.
p() { echo "DIFF::$1.$2=$3"; }
k=$1
p "$k" lib_files "$(ls -A vendor/lib 2>/dev/null | sort | tr '\n' ',')"
p "$k" leaf_files "$(ls -A vendor/lib/leaf 2>/dev/null | sort | tr '\n' ',')"
p "$k" sm_status "$(git submodule status --recursive 2>&1 | sed -E 's/ \(.*\)$//' | tr '\n' ';')"
p "$k" sm_url "$(git config --get submodule.vendor/lib.url 2>/dev/null | sed 's#\.git$##' || echo none)"
p "$k" sm_shallow "$(git -C vendor/lib rev-parse --is-shallow-repository 2>/dev/null || echo none)"
p "$k" sm_head "$(git -C vendor/lib symbolic-ref -q HEAD 2>/dev/null || echo detached)"
p "$k" sm_count "$(git -C vendor/lib rev-list --count HEAD 2>/dev/null || echo none)"
p "$k" status "$(git status --porcelain --ignore-submodules=none | tr '\n' ';')"
p "$k" version "$(cat vendor/lib/VERSION 2>/dev/null || echo none)"
exit 0
