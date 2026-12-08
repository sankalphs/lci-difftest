#!/usr/bin/env bash
# What a step sees of commits that the checkout did not fetch.
p=$1
BASE=$(cat .ci/base-sha)
echo "DIFF::${p}_shallow=$(git rev-parse --is-shallow-repository)"
echo "DIFF::${p}_count=$(git rev-list --count HEAD)"
echo "DIFF::${p}_cat_t=$(git cat-file -t "$BASE" 2>/dev/null || echo missing)"
git diff --quiet "$BASE" HEAD >/dev/null 2>&1
echo "DIFF::${p}_diff_rc=$?"
git log -1 --format=%s "$BASE" >/dev/null 2>&1
echo "DIFF::${p}_log_rc=$?"
git show "$BASE:README.txt" >/dev/null 2>&1
echo "DIFF::${p}_show_rc=$?"
echo "DIFF::${p}_alternates=$(test -s .git/objects/info/alternates && echo yes || echo no)"
echo "DIFF::${p}_head_ok=$(test "$(git rev-parse HEAD)" = "$GITHUB_SHA" && echo yes || echo no)"
