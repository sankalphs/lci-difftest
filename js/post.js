const fs = require('fs');
const f = process.env.RUNNER_TEMP + '/order';
fs.appendFileSync(f, process.env.STATE_n);
console.log(`DIFF::order=${fs.readFileSync(f, 'utf8')}`);
