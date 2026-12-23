const fs = require('fs');
const n = process.env.INPUT_NAME;
fs.appendFileSync(process.env.GITHUB_STATE, `who=${n}\n`);
fs.appendFileSync(process.env.GITHUB_OUTPUT, `v=${n}\n`);
setTimeout(() => process.exit(process.env.INPUT_FAIL === 'true' ? 1 : 0), 1000 * Number(process.env.INPUT_SECS));
