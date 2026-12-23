#!/bin/bash
# nr_refs.sh <new dir> <number of remote branches>: `lci run --isolate` with fetch-depth: 0 in a clone with many remote branches
set -e
mkdir "$1" && cd "$1" && git init -q -b main . && git config user.name t && git config user.email t@example.invalid
mkdir -p .github/workflows && cat > .github/workflows/w.yml <<'Y'
name: refs
on: push
jobs:
  full:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: 0}
      - run: echo "DIFF::branches=$(git branch -r | wc -l)"
Y
git add . && git commit -qm i && git remote add origin https://github.com/o/r.git
s=$(git rev-parse HEAD)
seq 1 "$2" | sed "s|.*|create refs/remotes/origin/team/ticket-& $s|" | git update-ref --stdin && git pack-refs --all
t=$(date +%s%N); lci run --json --isolate --no-cache > ../o.$2.json; echo "$2 branches: lci --isolate $(( ($(date +%s%N)-t)/1000000 )) ms"
t=$(date +%s%N); git init -q ../c.$2 && git -C ../c.$2 fetch -q --prune "$PWD" '+refs/remotes/origin/*:refs/remotes/origin/*'; echo "$2 branches: git fetch with one wildcard refspec $(( ($(date +%s%N)-t)/1000000 )) ms"
