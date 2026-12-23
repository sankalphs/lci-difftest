const fs = require('fs');
const s = process.env.INPUT_NUMS.split(',').map(Number).sort((a, b) => a - b);
const m = Math.floor(s.length / 2);
const med = s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
fs.appendFileSync(process.env.GITHUB_OUTPUT, `median=${med}\n`);
console.log(`DIFF::calc.median=${med}`);
const want = process.env.INPUT_WANT;
if (want && Number(want) !== med) { console.log(`::error::median ${med}, want ${want}`); process.exitCode = 1; }
