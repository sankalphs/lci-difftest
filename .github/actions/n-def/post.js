const fs = require('fs'), path = require('path');
const e = process.env;
const tag = e.INPUT_TAG;
const f = path.join(e.RUNNER_TEMP, 'xw-seq-' + e.GITHUB_JOB);
fs.appendFileSync(f, tag + ',');
console.log(`DIFF::${tag}.post=post|${e.INPUT_STATUS}|${fs.readFileSync(f, 'utf8')}`);
if (e.INPUT_POSTFAIL === 'true') { console.log('::error::post fail ' + tag); process.exitCode = 1; }
