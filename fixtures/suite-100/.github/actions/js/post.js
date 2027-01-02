const fs = require('fs');
const log = process.env.RUNNER_TEMP + '/js.log';
const n = fs.readFileSync(log, 'utf8').split('\n').filter((x) => x.startsWith('post')).length;
fs.appendFileSync(log, 'post\n');
console.log(`DIFF::post${n}=${process.env.STATE_who}`);
