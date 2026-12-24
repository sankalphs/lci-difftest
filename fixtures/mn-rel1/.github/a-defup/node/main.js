const fs = require('fs'), e = process.env;
console.log(`DIFF::${e.INPUT_TAG}.main=${e.INPUT_LATE} n=${e.INPUT_N} E1=${e.E1} act=${e.GITHUB_ACTION_PATH ? 1 : 0}`);
fs.appendFileSync(e.GITHUB_OUTPUT, `v=node-${e.INPUT_TAG}\n`);
fs.appendFileSync(e.GITHUB_STATE, `s=st-${e.INPUT_TAG}\n`);
console.log('::notice file=src/a.txt,line=1::note ' + e.INPUT_TAG);
if (e.INPUT_TAG.endsWith('bad')) process.exit(4);
