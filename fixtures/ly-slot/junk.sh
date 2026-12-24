git config user.name x; git config user.email x@example.invalid; git config core.fileMode false; git config alias.zz status
echo y > a/x; git stash -q; git checkout -q -b tmpb; echo q > new; git add new; git commit -q -m q; git tag tz; git update-index --assume-unchanged b/x; echo changed > b/x
git worktree add -q "$RUNNER_TEMP/wt" HEAD~0 2>/dev/null; git init -q nested; echo n > nested/f; mkdir -p ign; echo i > ign/i; mkfifo ff; ln -s /nonexistent dead
printf '#!/bin/sh\nexit 1\n' > .git/hooks/pre-commit; chmod +x .git/hooks/pre-commit; echo '*.txt text eol=crlf' > .git/info/attributes; echo zz > .git/info/exclude
git submodule init 2>/dev/null; chmod 700 a; chmod 600 a/x; touch .git/index.lock .git/shallow.lock .git/config.lock 2>/dev/null; git update-index --split-index 2>/dev/null; true
