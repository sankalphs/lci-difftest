const fs = require('fs');
const n = process.env.INPUT_NAME;
fs.appendFileSync(process.env.GITHUB_STATE, `n=${n}\n`);
setTimeout(() => {
  fs.appendFileSync(process.env.GITHUB_OUTPUT, `v=${n}\n`);
}, Number(process.env.INPUT_SECS) * 1000);
