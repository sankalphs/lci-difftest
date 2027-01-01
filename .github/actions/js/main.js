const fs = require('fs');
const l = process.env.INPUT_LABEL;
fs.appendFileSync(process.env.RUNNER_TEMP + '/js.log', `main-${l}\n`);
fs.appendFileSync(process.env.GITHUB_STATE, `who=${l}\n`);
fs.appendFileSync(process.env.GITHUB_OUTPUT, `label=${l}\n`);
if (process.env.INPUT_FAIL === 'true') { console.log('::error::planted js failure'); process.exitCode = 1; }
