#!/bin/bash
# nr_mklib.sh <dir>: the submodule `lib` of nr-min-coinputs and nr-min-subunpushed, with a commit that was never pushed.
# The commit is the same on every machine (fixed dates and content).
set -e
git init -q -b main "$1" && cd "$1"
echo 2 > VERSION && git add VERSION
GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.invalid \
GIT_AUTHOR_DATE='1700000000 +0000' GIT_COMMITTER_DATE='1700000000 +0000' git commit -q --no-gpg-sign -m 'version 2'
git rev-parse HEAD
