const fs = require('fs');
const path = require('path');
const e = process.env;
fs.appendFileSync(path.join(e.RUNNER_TEMP, `order-${e.GITHUB_JOB}.txt`), `pre:${e.INPUT_NAME}\n`);
fs.appendFileSync(e.GITHUB_STATE, `who=pre-${e.INPUT_NAME}\n`);
console.log(`DIFF::pre_${e.INPUT_NAME}=ran`);
