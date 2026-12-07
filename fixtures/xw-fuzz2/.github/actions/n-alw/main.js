const fs = require('fs');
const e = process.env;
const tag = e.INPUT_TAG;
let s = e.INPUT_STEPS || '';
try { s = JSON.stringify(JSON.parse(s)); } catch (x) { s = 'BAD:' + s.replace(/\s+/g, ''); }
console.log(`DIFF::${tag}=ran|${e.INPUT_STATUS}|${s}`);
fs.appendFileSync(e.GITHUB_OUTPUT, `v=${tag.replace(/\./g, '_')}\n`);
if (e.INPUT_FAIL === 'true') { console.log('::error::main fail ' + tag); process.exitCode = 1; }
