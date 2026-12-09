const { cls, report } = require('./lib.js');
const p = process.env.INPUT_PREFIX + 'post';
console.log(`DIFF::${p}_state=${process.env.STATE_uxs || 'none'}`);
report(p);
