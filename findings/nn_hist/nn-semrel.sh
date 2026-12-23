tree; c 'chore: base of nn-semrel'
c 'feat: first' src/add.js '// 1'
git branch pre
c 'fix(core): rounding' src/add.js '// 2'
c $'feat(api): sub\n\nCloses #3' src/add.js 'export const sub = (a, b) => a - b;'
wf; c $'refactor: names\n\nBREAKING CHANGE: add is now plus'
