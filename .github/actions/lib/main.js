// Shared main/post script of the tb-post actions. PHASE is set by the wrapper file.
const fs = require('fs');
const phase = process.argv[2] || 'main';
const mode = process.env.INPUT_MODE || '';
const name = process.env.INPUT_NAME || 'x';
console.log(`DIFF::${name}_${phase}=ran`);
if (phase === 'main') {
  fs.appendFileSync(process.env.GITHUB_STATE, `st=${name}-main\n`);
  if (mode === 'failmain') process.exit(3);
} else {
  console.log(`DIFF::${name}_${phase}_state=${process.env.STATE_st || 'none'}`);
  if (mode === 'failpost') process.exit(4);
  if (mode === 'sleeppost') {
    setTimeout(() => console.log(`DIFF::${name}_postdone=yes`), 80000);
  }
}
