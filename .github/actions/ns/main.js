const fs = require('fs'); const e = process.env;
fs.appendFileSync(e.GITHUB_STATE, 's1=before\n');
fs.appendFileSync(e.GITHUB_OUTPUT, 'o1=before\n');
console.log('DIFF::ns.main=1');
setInterval(() => {}, 1000);
let done = false;
const h = (sig) => {
  if (done) return; done = true;
  fs.appendFileSync(e.GITHUB_OUTPUT, 'o2=' + sig + '\n');
  fs.appendFileSync(e.GITHUB_ENV, 'QG_SIGENV=' + sig + '\n');
  fs.appendFileSync(e.GITHUB_STATE, 's2=' + sig + '\n');
  fs.appendFileSync(e.GITHUB_STEP_SUMMARY, 'qg-summary-' + sig + '\n');
  console.log('DIFF::ns.sig=' + sig);
  console.log('::notice::qg-sig-' + sig);
  process.exit(0);
};
process.on('SIGINT', () => h('int'));
process.on('SIGTERM', () => h('term'));
process.on('SIGBREAK', () => h('break'));
