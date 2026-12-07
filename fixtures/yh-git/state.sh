#!/usr/bin/env bash
# state.sh <label> [dir]: print the git state that a script sees, as DIFF markers.
l=$1
d=${2:-.}
cd "$d" 2>/dev/null || { echo "DIFF::${l}_dir=missing"; exit 0; }
if [ -d .git ]; then g=dir; elif [ -f .git ]; then g=file; else g=none; fi
echo "DIFF::${l}_dotgit=$g"
[ "$g" = none ] && exit 0
echo "DIFF::${l}_log=$(git log --oneline 2>/dev/null | wc -l | tr -d ' ')"
echo "DIFF::${l}_shallow=$(git rev-parse --is-shallow-repository 2>/dev/null)"
n=${GITHUB_REF_NAME#fx/}
echo "DIFF::${l}_tags=$(git tag -l "$n-*" | sed "s/^$n-/T-/" | sort | tr '\n' ' ')"
desc=$(git describe --tags --match "$n-*" 2>/dev/null) || desc=fail
echo "DIFF::${l}_describe=$(echo "$desc" | sed -E "s/^$n-/T-/; s/-g[0-9a-f]+\$/-gX/")"
echo "DIFF::${l}_abbrev=$(git rev-parse --abbrev-ref HEAD | sed "s#^$GITHUB_REF_NAME\$#BRANCH#")"
echo "DIFF::${l}_head_is_sha=$([ "$(git rev-parse HEAD)" = "$GITHUB_SHA" ] && echo yes || echo no)"
c=$(git branch -r | wc -l | tr -d ' ')
[ "$c" -gt 1 ] && c=many
echo "DIFF::${l}_remote_branches=$c"
echo "DIFF::${l}_status=$(git status --porcelain | wc -l | tr -d ' ')"
