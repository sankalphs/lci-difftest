const fs = require('fs');
const path = require('path');
const e = process.env;
const f = path.join(e.RUNNER_TEMP, `order-${e.GITHUB_JOB}.txt`);
const name = e.INPUT_NAME;
fs.appendFileSync(f, `m:${name}\n`);
fs.appendFileSync(e.GITHUB_STATE, `who=${name}\n`);
console.log(`DIFF::main_${name}_state_seen=${e.STATE_who === undefined ? 'unset' : e.STATE_who}`);
if (e.INPUT_FAIL === 'true') {
  console.log(`::error::planted main failure ${name}`);
  process.exitCode = 1;
}
