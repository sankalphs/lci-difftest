tree; printf 'node_modules\nst.json\n' > .gitignore; c 'chore: base of nn-changesets'
git branch "fx/$N-base"; git branch pre
printf -- '---\n"@nn/core": minor\n---\n\nA new option\n' > .changeset/brave-cats-run.md; c 'feat(core): option' packages/core/i.js '// opt'
c 'WIP stuff.' packages/ui/i.js '// wip'
printf -- '---\n"@nn/cli": patch\n---\n\nFix the exit code\n' > .changeset/tidy-dogs-sit.md; c 'fix(cli): exit code' packages/cli/i.js '// exit'
wf; c 'ci: workflow'
