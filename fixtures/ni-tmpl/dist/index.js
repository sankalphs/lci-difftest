const ms=n=>n/1000+'s';
// main
const fs = require('fs');
var raw = process.env.INPUT_MILLISECONDS;
const n = Number(raw);
if (Number.isNaN(n)) { console.log('::error::milliseconds not a number'); process.exitCode = 1; }
else setTimeout(() => fs.appendFileSync(process.env.GITHUB_OUTPUT, `time=${new Date().toTimeString()}\nms=${ms(n * 1000)}\n`), n);
