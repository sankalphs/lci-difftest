const v8 = require('v8'), fs = require('fs');
const mb = Math.round(v8.getHeapStatistics().heap_size_limit / 1048576);
const base = process.env.QG_BASE;
if (!base) fs.appendFileSync(process.env.GITHUB_OUTPUT, 'mb=' + mb + '\n');
else console.log('DIFF::hl.flag_lowers_limit=' + (mb < Number(base)));
