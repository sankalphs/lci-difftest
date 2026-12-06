const c = require('./names.json');
for (const n of c) {
  const v = process.env[n];
  const s = v === undefined ? 'unset' : v === '' ? 'empty' : 'set';
  console.log(`DIFF::${process.env.INPUT_TAG}_${n}=${s}`);
}
const names = Object.keys(process.env).filter(n => /^(GITHUB_|RUNNER_|ACTIONS_)/i.test(n)).sort();
console.log(`NAMES::${process.env.INPUT_TAG}::${names.join(' ')}`);
