# hist.sh <state>: makes $RUNNER_TEMP/<state> with a history of its own; web depends on core, web has the planted bug
set -e
o=$RUNNER_TEMP/$1.git; w=$RUNNER_TEMP/$1; s=$RUNNER_TEMP/$1.src
export GIT_AUTHOR_NAME=a GIT_AUTHOR_EMAIL=a@example.invalid GIT_COMMITTER_NAME=a GIT_COMMITTER_EMAIL=a@example.invalid
export GIT_CONFIG_GLOBAL=$RUNNER_TEMP/$1.cfg; : > "$GIT_CONFIG_GLOBAL"
mkdir "$s"; cp -r package.json pnpm-workspace.yaml lerna.json .gitignore packages "$s"; git init -q --bare -b main "$o"
cd "$s"; git init -q -b main; git remote add origin "file://$o"
git add -A; git commit -qm base; git tag -a @m/core@1.0.0 -m c; git tag -a @m/web@1.0.0 -m w; git tag -a @m/docs@1.0.0 -m d
git switch -qc feat; echo '# x' >> packages/core/t.sh; git commit -qam 'feat: core'
git switch -q main; echo '# y' >> packages/docs/t.sh; git commit -qam 'docs: main moved on'
git push -q origin main feat --tags
case $1 in merge) git merge -q --no-ff -m merge feat; git push -q origin main;; esac
case $1 in shallow) git clone -q --depth 1 -b feat "file://$o" "$w";; merge) git clone -q -b main "file://$o" "$w";; *) git clone -q -b feat "file://$o" "$w";; esac
cd "$w"
case $1 in edit) echo '# z' >> packages/docs/t.sh; echo n > packages/docs/new.txt;; notags) git tag -d $(git tag) > /dev/null;; esac
