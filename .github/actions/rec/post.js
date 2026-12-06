const fs = require('fs');
const path = require('path');
const e = process.env;
const f = path.join(e.RUNNER_TEMP, `order-${e.GITHUB_JOB}.txt`);
const name = e.INPUT_NAME;
fs.appendFileSync(f, `p:${name}\n`);
const seq = fs.readFileSync(f, 'utf8').trim().split(/\r?\n/).join(',');
console.log(`DIFF::post_${name}=${seq}`);
console.log(`DIFF::post_${name}_state=${e.STATE_who === undefined ? 'unset' : e.STATE_who}|${e.WANT_POST || 'noenv'}`);
