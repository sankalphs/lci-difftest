const fs = require('fs');
const { report } = require('./lib.js');
const p = process.env.INPUT_PREFIX;
report(p);
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'nv=1\n');
fs.appendFileSync(process.env.GITHUB_STATE, 'uxs=1\n');
