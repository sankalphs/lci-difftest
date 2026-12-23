#!/usr/bin/env bash
# Build a repository with a history, tags, a bug between v1.1.0 and v1.2.0, a submodule and a bare remote.
set -euo pipefail
root=$1
export GIT_AUTHOR_NAME=bot GIT_AUTHOR_EMAIL=bot@example.invalid GIT_COMMITTER_NAME=bot GIT_COMMITTER_EMAIL=bot@example.invalid
export GIT_CONFIG_COUNT=2 GIT_CONFIG_KEY_0=init.defaultBranch GIT_CONFIG_VALUE_0=main GIT_CONFIG_KEY_1=protocol.file.allow GIT_CONFIG_VALUE_1=always
mkdir -p "$root" && cd "$root"
git init -q --bare origin.git
git init -q --bare sub.git
git clone -q sub.git sub-work 2>/dev/null; (cd sub-work && echo lib > lib.txt && git add . && git commit -qm 'sub: init' && git push -q origin HEAD:main)
git clone -q origin.git work 2>/dev/null; cd work
t=1700000000
c() { t=$((t + 86400)); GIT_AUTHOR_DATE="$t +0000" GIT_COMMITTER_DATE="$t +0000" git commit -q --allow-empty -m "$1"; }
printf '#!/bin/sh\necho $(($1 + $2))\n' > add.sh; chmod +x add.sh; git add .; c 'feat: add'
git tag -a v1.0.0 -m 'first release'
echo a > a.txt; git add .; c 'fix: a (#3)'
c 'docs: readme [skip ci]'; git tag v1.1.0
for i in 1 2 3 4 5 6; do
  [ "$i" = 4 ] && sed -i 's/+/-/' add.sh
  echo "$i" > "f$i"; git add .; c "chore: step $i"
done
git submodule --quiet add ../sub.git vendor/sub; c 'feat!: vendored sub'
git checkout -qb side; echo side > side.txt; git add .; c 'feat: side'
git checkout -q main; echo m > m.txt; git add .; c 'fix: main'
t=$((t + 86400)); GIT_AUTHOR_DATE="$t +0000" GIT_COMMITTER_DATE="$t +0000" git merge -q --no-ff side -m 'Merge side'
git push -q origin main side --tags
