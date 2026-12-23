const fs = require('fs');
const n = process.env.INPUT_NAME, t = `tok-${n}-s3cret`;
console.log(`::add-mask::${t}`);
fs.appendFileSync(process.env.GITHUB_OUTPUT, `token=${t}\n`);
fs.appendFileSync(process.env.GITHUB_ENV, `LEASE_${n.toUpperCase()}=${t}\n`);
fs.appendFileSync(process.env.GITHUB_STATE, `n=${n}\n`);
