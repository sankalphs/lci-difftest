const fs = require('fs');
const n = fs.readFileSync(process.env.INPUT_FILE, 'utf8').trim();
fs.appendFileSync(process.env.GITHUB_OUTPUT, `n=${n}\n`);
console.log(`DIFF::n=${n}`);
